from contextlib import closing
import json
import pathlib
import sqlite3

from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from KnownWer import ReadRegular, Record
from ParallelHost import RoutineHost
from PassingSuccessor import ReadObject
from Records import digest
from SeedNativeEvidence import verify_bundle


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(ReadRegular(path))


def evidence(stage, source, pin, fresh):
    run = stage / 'RoutineProof' / 'Run'
    directory = run.parent
    _, derived = RoutineHost(directory, fresh)
    plan = read(run / 'AuthoringPlan.json')
    configured = read(run / 'SolidWorksHost.json')
    host = read(derived['path'])
    require(all(configured.get(k) == v for k, v in host.items()) and
            set(configured) - set(host) <= {'native_environment', 'routine_queue'} and
            configured['routine_queue'] == str(run / 'SolidWorksQueue'), 'routine worker host differs')
    require(plan['source_revision'] == pin and plan['solidworks_batch_size'] == 1 and
            plan['solidworks_verification_mode'] == 'document_reopen', 'routine plan differs')
    (sample, selection), = plan['samples'].items()
    case = {k:v for k,v in selection['case'].items() if k != 'id'}
    from InferenceGrid.Authoring.ReadCases import MakeCase
    intended = read(stage / 'SeedQualification.json')['cases'][0]
    require(selection == MakeCase('solidworks', intended['feature'], intended, 'qualification', Required=True),
            'bounded case differs from selected control')
    case_pin = digest({'schema_version':1, 'samples':[{'sample':sample, 'case':case}]})
    capture = 'catalogue-capture-batch:' + digest([plan['inputs_sha256'], case_pin])
    decode = 'catalogue-decode:' + digest([capture, sample])
    ledger = run / 'Store/ledger.sqlite3'
    require(ledger.resolve(strict=True) == ledger, 'redirected routine ledger')
    with closing(sqlite3.connect(ledger.as_uri()+'?mode=ro', uri=True)) as db:
        rows = db.execute('select id,state,result,definition from jobs').fetchall()
        require(not db.execute('select count(*) from attempts where ended is null').fetchone()[0], 'open routine attempt')
    jobs = {key:(result,json.loads(definition)) for key,state,result,definition in rows if state=='completed'}
    require(len(rows)==2 and set(jobs)=={capture,decode}, 'bounded capture and decode must complete')
    capture_pin, definition = jobs[capture]
    result = ReadObject(run, capture_pin)
    records = result['result']['records']
    require(result['result']['outcome']=='completed' and definition['tool_version']==pin and
            records['execution']['definition_sha256']==digest(definition) and
            records['execution']['input_sha256']=={'cases':case_pin} and records['source_pins']==ReadSolidPins(pin, source),
            'capture execution differs from candidate')
    report, = ReadObject(run, result['output_artifacts']['report']['sha256'])['cases']
    capture_dir = pathlib.Path(report['native_batch']['directory'])
    require(capture_dir.resolve(strict=True)==capture_dir and capture_dir.parent.parent==run/'NativeAttempts',
            'capture directory escaped routine run')
    config, = capture_dir.glob('Case*/ConfiguredCase.json')
    verified = VerifySolid(case, config.parent, Routine=True)
    require(verified == {k:v for k,v in report.items() if k not in ('native_batch','routine_receipt')}, 'saved-file evidence differs')
    receipt = read(config.parent/'Routine.json')
    queue = run/'SolidWorksQueue'
    generation = read(queue/'Active.json')['generation']
    require(len(generation)==32 and all(c in '0123456789abcdef' for c in generation), 'invalid owner generation')
    owner = queue/generation
    ready = read(owner/'ready.json')
    response_path, = (owner/'completed').glob('*.response.json')
    response = read(response_path)
    manifest = Record(capture_dir/'BatchManifest.json')
    require(report['routine_receipt']==receipt and receipt['revision']==ready['revision']==pin and
            receipt['pid']==ready['pid'] and receipt['created']==ready['created'] and
            response==dict(status='completed',revision=pin,sha256=manifest['sha256'],pid=ready['pid'],created=ready['created']) and
            receipt['manifest_sha256']==manifest['sha256'] and (owner/'stop').is_file(), 'owner evidence differs')
    request_path = response_path.with_name(response_path.name.replace('.response.json','.request.json'))
    request = read(request_path)
    require(request['revision']==pin and request['manifest']==manifest['path'] and request['sha256']==manifest['sha256'],
            'owner request differs from capture')
    native_exit = read(owner/'first-owner.json')
    require(native_exit['pid']==ready['pid'] and native_exit['created']==ready['created'] and
            native_exit['owned_process_exit_observed'] is True and native_exit['forced_owned_cleanup'] is False and
            native_exit['unrelated_processes_preserved'] is True and not (owner/'failure.json').exists(),
            'native owner failed clean exit')
    exit_record = read(owner/'OwnerExit.json')
    require(exit_record==dict(revision=pin,pid=ready['pid'],created=ready['created'],exit_code=0), 'routine owner exit differs')
    archives = {pathlib.Path(item['path']).name:{k:item[k] for k in ('sha256','size_bytes')} for item in verified['archives']}
    require(records['cases']=={sample:dict(case=case, native_verified=False, verification_mode='document_reopen',
            bundle_artifact='bundle.0',archives=archives)} and records['bundles']=={'bundle.0':archives}, 'routine case attestation differs')
    bundle = result['output_artifacts']['bundle.0']
    verify_bundle(run,bundle,archives)
    decode_pin, decoder = jobs[decode]
    decoded = ReadObject(run, decode_pin)['result']
    execution = decoded['records']['execution']
    require(decoder['tool_version']==pin and decoder['depends_on']==[capture] and decoded['outcome']=='completed' and
            execution['definition_sha256']==digest(decoder) and execution['input_sha256']=={'bundle':bundle['sha256'],'native.accepted':capture_pin},
            'decoder did not consume the published routine bundle')
    return dict(candidate=pin, fresh_host=fresh, routine_host=derived, plan=Record(run/'AuthoringPlan.json'),
                capture=capture_pin, bundle=bundle, decode=decode_pin, owner=Record(owner/'OwnerExit.json'),
                manifest=manifest, native_verified=False)
