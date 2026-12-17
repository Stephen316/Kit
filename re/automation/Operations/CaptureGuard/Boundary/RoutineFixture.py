"""Disposable operator evidence. Every archive contains explicit fixture text."""
import hashlib
import io
import json
import math
from pathlib import Path
import sqlite3
import subprocess
import zipfile

from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
from InferenceGrid.Authoring.NativeSources import KSourceFiles
from InferenceGrid.Authoring.ReadCases import MakeCase
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from KnownWer import Record
from Records import canonical, digest


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding='utf-8')


def source_revision(stage):
    source = stage / 'Source'
    source.mkdir()
    for name in KSourceFiles:
        path = source/name
        path.parent.mkdir(parents=True, exist_ok=True)
        original = Path(__file__).resolve().parents[5] / name
        path.write_bytes(original.read_bytes() if path.suffix=='.py' else b'operator fixture input\n')
    commands = [['init','-q'], ['config','core.longpaths','true'], ['add','-f','--','.'],
                ['-c','user.name=Fixture','-c','user.email=fixture@example.invalid',
                 '-c','commit.gpgsign=false','commit','-qm','disposable fixture']]
    for command in commands:
        subprocess.run(['git','-c','core.autocrlf=false','-C',str(source),*command],check=True)
    return subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()


def shape(diameter, plane='Front Plane'):
    return dict(body_count=0, sketches=[dict(fully_defined=True,support_name=plane,support_type=4,
                section_area_mm2=math.pi*diameter**2/4)],feature_tree=[dict(suppressed=False,error_code=0,
                warning=False,dimensions=[dict(name='diameter_mm',system_value=diameter/1000)])],
                open_status=dict(errors=0,warnings=0))


def populate_routine(fixture):
    ops=fixture.ops
    stage=fixture.stage
    if stage.name!='CombinedPin-fixture' or ops.MANIFEST['pr_url']!='fixture':
        raise ValueError('routine fixture requires a disposable operator stage')
    directory=stage/'RoutineProof'
    run=directory/'Run'
    directory.mkdir()
    pin=ops.MANIFEST['candidate_pin']
    _,fresh=ops.accepted_canary()
    commands=ops.routine_commands(fresh)
    prepare=commands[0][1]
    configured=json.loads(Path(prepare[prepare.index('--solidworks-host')+1]).read_bytes())
    queue=run/'SolidWorksQueue'
    put(run/'SolidWorksHost.json',dict(configured,routine_queue=str(queue)))
    intended=json.loads((stage/'SeedQualification.json').read_bytes())['cases'][0]
    selection=MakeCase('solidworks',intended['feature'],intended,'qualification',Required=True)
    case={k:v for k,v in selection['case'].items() if k!='id'}
    sample='solidworks:'+selection['case']['id']
    inputs=digest([pin,'qualification',[selection]])
    put(run/'AuthoringPlan.json',dict(source_revision=pin,solidworks_batch_size=1,solidworks_verification_mode='document_reopen',
                                     inputs_sha256=inputs,samples={sample:selection}))
    capture=run/'NativeAttempts/fixture/Capture'
    output=capture/'CaseFixture'
    part=output/'P02'
    put(output/'ConfiguredCase.json',case)
    config=Record(output/'ConfiguredCase.json')['sha256']
    put(capture/'BatchManifest.json',dict(schema=1,cases=[dict(configuration=str(output/'ConfiguredCase.json'),output=str(output))]))
    manifest=Record(capture/'BatchManifest.json')
    diameter=case['parameters']['diameter_mm']
    normal=shape(diameter)
    edited=shape(diameter*1.1)
    right=shape(diameter,'Right Plane')
    files={'P02-solidworks-'+key+'.SLDPRT':value for key,value in
           [('baseline-a',normal),('baseline-b',normal),('edit',edited),('units-inch',normal),('plane-yz',right)]}
    baseline,_,edit,*_=files
    saves=[]
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as archive:
        for name in files:
            raw=('operator fixture only: '+name).encode()
            part.mkdir(exist_ok=True)
            (part/name).write_bytes(raw)
            archive.writestr(name,raw)
            saves.append(dict(file=name,size_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),save_errors=0,save_warnings=0))
    control=dict(native_sha256=config,body_count=1,volume_mm3=1,center_of_mass_mm=[0,0,0])
    identity=dict(pid=1234,created=12345,revision=pin)
    observed=dict(healthy_control_before=control,healthy_control_after=control,baseline=normal,
                  document_reopen=dict(measurements=normal),unchanged_rebuild=normal,
                  edits=[dict(parameter='diameter_mm',edited=edited,restored=normal,saved_file=edit)],
                  variants=[dict(variant='units-inch',reading=normal),dict(variant='plane-yz',reading=right)],reopened_files=files)
    put(part/'measurements.json',dict(recipe_id='P02',configuration_sha256=config,configured_case=case,errors=[],saves=saves,
        observations=observed,verification_mode='document_reopen',authoring_process_id=identity['pid'],reopen_process_id=identity['pid']))
    put(part/'receipt.json',dict(recipe_id='P02',configuration_sha256=config,errors=0,native_files=saves,
                                 measurement_receipt_sha256=Record(part/'measurements.json')['sha256']))
    put(part/'first.json',dict(first_save=saves[0]))
    receipt=dict(identity,schema=1,mode='document_reopen',manifest_sha256=manifest['sha256'],configuration_sha256=config,
                 documents_before_reopen=0,documents_after=0,baseline_unloaded=True,baseline_sha256=saves[0]['sha256'])
    put(output/'Routine.json',receipt)
    report=VerifySolid(case,output,Routine=True)
    report.update(native_batch=dict(directory=str(capture)),routine_receipt=receipt)
    generation='a'*32
    owner=queue/generation
    put(queue/'Active.json',dict(generation=generation))
    put(owner/'ready.json',identity)
    put(owner/'completed/fixture.request.json',dict(manifest=manifest['path'],sha256=manifest['sha256'],revision=pin))
    put(owner/'completed/fixture.response.json',dict(identity,status='completed',sha256=manifest['sha256']))
    put(owner/'first-owner.json',dict(identity,owned_process_exit_observed=True,forced_owned_cleanup=False,unrelated_processes_preserved=True))
    put(owner/'OwnerExit.json',dict(identity,exit_code=0))
    (owner/'stop').touch()
    def blob(data):
        key=hashlib.sha256(data).hexdigest()
        path=run/'Store/objects'/key[:2]/key
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
        return key
    def obj(value):
        return blob(canonical(value).encode())
    case_pin=obj(dict(schema_version=1,samples=[dict(sample=sample,case=case)]))
    capture_job='catalogue-capture-batch:'+digest([inputs,case_pin])
    decode_job='catalogue-decode:'+digest([capture_job,sample])
    definition=dict(tool_version=pin,options=dict(cases_sha256=case_pin))
    archive_map={item['file']:{k:item[k] for k in ('sha256','size_bytes')} for item in saves}
    records=dict(execution=dict(definition_sha256=digest(definition),input_sha256=dict(cases=case_pin)),
                 source_pins=ReadSolidPins(pin,ops.SOURCE),cases={sample:dict(case=case,native_verified=False,
                 verification_mode='document_reopen',bundle_artifact='bundle.0',archives=archive_map)},bundles={'bundle.0':archive_map})
    raw=stream.getvalue()
    bundle=dict(sha256=blob(raw),size_bytes=len(raw))
    result=obj(dict(result=dict(outcome='completed',records=records),output_artifacts={'bundle.0':bundle,'report':dict(sha256=obj(dict(cases=[report])))}))
    decoder=dict(tool_version=pin,depends_on=[capture_job])
    execution=dict(definition_sha256=digest(decoder),input_sha256={'bundle':bundle['sha256'],'native.accepted':result})
    decoded=obj(dict(result=dict(outcome='completed',records=dict(execution=execution))))
    from CheckBundleOps import ledger
    ledger(run)
    with sqlite3.connect(run/'Store/ledger.sqlite3') as db:
        db.executemany('insert into jobs values (?,?,?,?,?)',[(capture_job,'capture.catalogue.solidworks.batch','completed',result,json.dumps(definition)),
                    (decode_job,'catalogue.decode','completed',decoded,json.dumps(decoder))])
    db.close()
    for name,command in commands:
        put(directory/(name+'.stdout'),dict(status='completed'))
        (directory/(name+'.stderr')).write_bytes(b'')
        put(directory/(name+'.json'),dict(command=command,exit_code=0,stdout=Record(directory/(name+'.stdout')),
                                           stderr=Record(directory/(name+'.stderr'))))
    put(stage/'RoutineAccepted.json',ops.routine_record(fresh))
    ops.accepted_routine()
