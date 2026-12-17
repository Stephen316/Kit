import json
import pathlib
import sqlite3
import sys

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent), str(here.parents[2]), str(here.parents[4]/'src')]
from Records import canonical,digest
from InferenceGrid.Authoring.ReadCases import MakeCase
from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from KnownWer import Record


INPUTS = {'SeedHoldout': {'schema_version': 1,
                 'cases': [{'application': 'solidworks',
                            'feature': 'family:revolve:midplane-revolve',
                            'parameters': {'height_mm': 10.1507}},
                           {'application': 'solidworks',
                            'feature': 'family:revolve:two-direction-revolve',
                            'parameters': {'height_mm': 11.8495}},
                           {'application': 'solidworks',
                            'feature': 'family:revolve:midplane-revolve',
                            'parameters': {'height_mm': 10.3207}},
                           {'application': 'solidworks',
                            'feature': 'family:revolve:two-direction-revolve',
                            'parameters': {'height_mm': 12.0395}},
                           {'application': 'solidworks',
                            'feature': 'family:revolve:midplane-revolve',
                            'parameters': {'height_mm': 10.4907}},
                           {'application': 'solidworks',
                            'feature': 'family:revolve:two-direction-revolve',
                            'parameters': {'height_mm': 12.229500000000002}}]},
 'SeedQualification': {'schema_version': 1,
                       'cases': [{'application': 'solidworks',
                                  'feature': 'family:sketchconics:circle',
                                  'parameters': {'diameter_mm': 10.0}},
                                 {'application': 'solidworks',
                                  'feature': 'family:bodytransform:move-bodies',
                                  'parameters': {'dx_mm': 10.0}},
                                 {'application': 'solidworks',
                                  'feature': 'family:sketchconics:circle',
                                  'parameters': {'diameter_mm': 10.23}},
                                 {'application': 'solidworks',
                                  'feature': 'family:bodytransform:move-bodies',
                                  'parameters': {'dx_mm': 10.29}},
                                 {'application': 'solidworks',
                                  'feature': 'family:sketchconics:circle',
                                  'parameters': {'diameter_mm': 10.46}},
                                 {'application': 'solidworks',
                                  'feature': 'family:bodytransform:move-bodies',
                                  'parameters': {'dx_mm': 10.58}}]},
 'CanaryCases': [{'recipe': 'revolve-midplane', 'parameters': {'height_mm': 10.1507}},
                 {'recipe': 'revolve-two-direction', 'parameters': {'height_mm': 11.8495}},
                 {'recipe': 'P02', 'parameters': {'diameter_mm': 10.0}},
                 {'recipe': 'move-body', 'parameters': {'dx_mm': 10.0}},
                 {'recipe': 'revolve-midplane', 'parameters': {'height_mm': 10.3207}},
                 {'recipe': 'revolve-two-direction', 'parameters': {'height_mm': 12.0395}},
                 {'recipe': 'P02', 'parameters': {'diameter_mm': 10.23}},
                 {'recipe': 'move-body', 'parameters': {'dx_mm': 10.29}},
                 {'recipe': 'revolve-midplane', 'parameters': {'height_mm': 10.4907}},
                 {'recipe': 'revolve-two-direction',
                  'parameters': {'height_mm': 12.229500000000002}},
                 {'recipe': 'P02', 'parameters': {'diameter_mm': 10.46}},
                 {'recipe': 'move-body', 'parameters': {'dx_mm': 10.58}}]}


def put(path,value):
    path.write_text(json.dumps(value))


def prepare(fixture):
    ops=fixture.ops
    for name,value in INPUTS.items():
        put(fixture.stage/(name+'.json'),value)
    host=fixture.home/'FixtureHost.json'
    put(host,dict(desktop_workers=3,verification_mode='fresh_process'))
    rows=[dict(case=ValidateSolid(item) if item['recipe']=='P02' else CompileRecipe(item),verification_mode='fresh_process') for item in INPUTS['CanaryCases']]
    record=fixture.stage/'CanaryResult.json'
    put(record,dict(host=Record(host),source_pin=ops.MANIFEST['candidate_pin'],report=rows,accepted=12,rejected=0))
    put(fixture.stage/'CanaryAccepted.json',dict(host=Record(host),source_pin=ops.MANIFEST['candidate_pin'],result=Record(record)))
    return host


def native_row(case):
    import hashlib
    data=canonical(case).encode()
    return dict(case=case,verification_mode='fresh_process',archives=[dict(path='fixture.SLDPRT',size_bytes=len(data),sha256=hashlib.sha256(data).hexdigest())],
                desktop_checkpoint=dict(sha256=digest(case),reused=False))


def fixture_native(*args):
    from unittest.mock import patch
    from SeedNativeEvidence import verify_native
    class Checkpoints:
        def __init__(self,*args,**kwargs): pass
        def load(self,cases):
            self.reports={digest(case):native_row(case) for case in cases}
    with patch('SeedNativeEvidence.CatalogueCheckpoints',Checkpoints):
        verify_native(*args)


def worker(run,mode,host,pin,scenario):
    from CheckBundleOps import ledger
    ledger(run)
    def obj(value):
        key=digest(value)
        path=run/'Store/objects'/key[:2]/key
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(canonical(value).encode())
        return key
    selected=[MakeCase('solidworks',item['feature'],item,mode,Required=True) for item in INPUTS['Seed'+mode.capitalize()]['cases']]
    samples={'solidworks:'+item['case']['id']:item for item in selected}
    inputs=digest([pin,mode,selected])
    put(run/'AuthoringPlan.json',dict(mode=mode,samples=samples,inputs_sha256=inputs,source_revision=pin))
    unresolved=scenario=='valid' and mode=='holdout'
    status='decode_unresolved' if unresolved else 'read'
    put(run/'CatalogueResult.json',dict(status='coverage_incomplete' if unresolved else 'completed',
        plan_sha256=inputs,supervisor_failures=[],native_verified_samples=6,
        samples={key:dict(native_verified=True,status=status) for key in samples}))
    for name in ('AuthoringRun','Supervisor','Registry','AuthoringSubmissions'):
        put(run/(name+'.json'),{})
    (run/'SolidWorksHost.json').write_bytes(host.read_bytes())
    batch=[dict(sample=key,case={k:v for k,v in item['case'].items() if k!='id'}) for key,item in samples.items()]
    if scenario=='missing':batch.pop()
    if scenario=='duplicate':batch[-1]=batch[0]
    if scenario=='substituted':batch[-1]=dict(batch[-1],case=batch[0]['case'])
    case_pin=obj(dict(schema_version=1,samples=batch))
    import io,zipfile,hashlib
    definition=dict(tool_version=pin,rule_version='fixture',options=dict(cases_sha256=case_pin))
    execution=dict(tool_version=pin,rule_version='fixture',definition_sha256=digest(definition),input_sha256=dict(cases=case_pin))
    rows=[native_row(x['case']) for x in batch]
    artifacts={'report':dict(sha256=obj(dict(cases=rows)))}
    proofs,bundles={},{}
    for index,(sample,row) in enumerate(zip(batch,rows)):
        role=f'bundle.{index}'
        archive=row['archives'][0]
        manifest={archive['path']:{k:archive[k] for k in ('sha256','size_bytes')}}
        bundles[role]=manifest
        proofs[sample['sample']]=dict(case=sample['case'],native_verified=scenario!='unaccepted',verification_mode='fresh_process',bundle_artifact=role,archives=manifest)
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as bundle:
            bundle.writestr(archive['path'],canonical(sample['case']).encode())
        data=buf.getvalue()
        key=hashlib.sha256(data).hexdigest()
        path=run/'Store/objects'/key[:2]/key
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
        artifacts[role]=dict(sha256=key,size_bytes=len(data))
    records=dict(cases=proofs,application='solidworks',source_pins=[dict(path='fixture')],execution=execution,bundles=bundles)
    result=obj(dict(output_artifacts=artifacts,result=dict(outcome='completed',artifacts=artifacts,records=records)))
    with sqlite3.connect(run/'Store/ledger.sqlite3') as db:
        db.execute('insert into jobs values (?,?,?,?,?)',('catalogue-capture-batch:'+digest([inputs,case_pin]),'fixture' if scenario=='fixture' else 'capture.catalogue.solidworks.batch','completed',result,json.dumps(definition)))
    db.close()


def populate(fixture, *, routine=True):
    host=prepare(fixture)
    entries=[]
    receipt,record=fixture.ops.accepted_canary()
    for i,(mode,filename) in enumerate(fixture.ops.SEEDS,16):
        run=fixture.home/('Run'+str(i))
        worker(run,mode,host,fixture.ops.MANIFEST['candidate_pin'],'valid')
        fixture.ops.record_seed_exit(run,mode,2 if mode=='holdout' else 0)
        entries.append(fixture.ops.seed_entry(run,mode,filename,record,receipt))
    put(fixture.stage/'SeedEntries.json',entries)
    if routine:
        from RoutineFixture import populate_routine
        populate_routine(fixture)


def exercise(directory):
    from CheckBundleOps import Fixture
    import subprocess
    from unittest.mock import patch
    invoke=subprocess.run
    for scenario in ('fixture','missing','duplicate','substituted','unaccepted','valid'):
        fixture=Fixture(directory,scenario)
        host=prepare(fixture)
        ops=fixture.ops
        def child(command,**kwargs):
            try:
                host.open('ab').close()
            except PermissionError:
                pass
            else:
                raise AssertionError('host lock released before worker')
            mode=command[command.index('--capture-mode')+1]
            return invoke([sys.executable,'-B',__file__,command[command.index('--directory')+1],mode,str(host),ops.MANIFEST['candidate_pin'],scenario],capture_output=True,text=True)
        before_seed=fixture.runtime_bytes()
        with patch.object(subprocess,'run',child):
            if scenario=='valid':
                ops.seed()
            else:
                try: ops.seed()
                except ValueError as error:
                    expected={'fixture':'seed lacks exact completed capture coverage','missing':'seed lacks exact completed capture coverage',
                              'duplicate':'seed bundle differs from its verified case archives',
                              'substituted':'seed capture contains duplicate, substituted or unaccepted case',
                              'unaccepted':'seed case lacks positive native acceptance'}
                    assert str(error)==expected[scenario],error
                else: raise AssertionError('seed accepted '+scenario)
                assert not (fixture.stage/'SeedEntries.json').exists()
                assert fixture.runtime_bytes()==before_seed and not (fixture.stage/'InstalledArchive').exists()
                print('refused seed',scenario)
                continue
        path=fixture.stage/'SeedEntries.json'
        entries=json.loads(path.read_bytes())
        from RoutineFixture import populate_routine
        populate_routine(fixture)
        before=fixture.runtime_bytes()
        for bad in ([],entries[::-1],[entries[0]]*2,[dict(entries[0],source_pin='bad'),entries[1]],
                    [dict(entries[0],generated_host={}),entries[1]],[entries[0],dict(entries[1],hashes={})]):
            put(path,bad)
            try: ops.install()
            except ValueError as error:
                expected=('install requires qualification and holdout seeds' if not bad else
                          'invalid or reused seed run' if bad==[entries[0]]*2 else
                          'seed plan differs from intended six cases or source' if bad==entries[::-1] else
                          'seed entry differs from sealed evidence')
                assert str(error)==expected,error
            else: raise AssertionError('install accepted altered entries')
            assert fixture.runtime_bytes()==before and not (fixture.stage/'InstalledArchive').exists()
        put(path,entries)
        proof=entries[1]['captures'][0]['report']
        blob=pathlib.Path(entries[1]['run'])/'Store/objects'/proof[:2]/proof
        original=blob.read_bytes()
        blob.write_bytes(b'{}')
        try: ops.install()
        except ValueError as error:
            assert str(error)=='completed capture object changed',error
        else: raise AssertionError('install accepted altered report')
        assert fixture.runtime_bytes()==before and not (fixture.stage/'InstalledArchive').exists()
        blob.write_bytes(original)
        for entry in entries:
            from PassingSuccessor import ReadObject
            run=pathlib.Path(entry['run'])
            for filename in ('CatalogueResult.json','SeedWorkerExit.json'):
                evidence=run/filename
                original=evidence.read_bytes()
                evidence.rename(run/(filename+'.retained'))
                try: ops.install()
                except FileNotFoundError: pass
                else: raise AssertionError('install accepted missing '+filename)
                assert fixture.runtime_bytes()==before and not (fixture.stage/'InstalledArchive').exists()
                changed=json.loads(original)
                if filename=='CatalogueResult.json':
                    changed['supervisor_failures']=['post-seed change']
                else:
                    changed['exit_code']=0 if changed['exit_code']==2 else 2
                put(evidence,changed)
                try: ops.install()
                except ValueError as error:
                    assert str(error) in ('seed worker receipt differs from cohort or catalogue report',
                        'seed requires settled catalogue results and six native verified samples'),error
                else: raise AssertionError('install accepted modified '+filename)
                assert fixture.runtime_bytes()==before and not (fixture.stage/'InstalledArchive').exists()
                evidence.write_bytes(original)
                print('refused missing and altered',entry['seed_mode'],filename)
            key=ReadObject(run,entry['captures'][0]['result'])['output_artifacts']['bundle.5']['sha256']
            bundle=run/'Store/objects'/key[:2]/key
            saved=bundle.read_bytes()
            bundle.write_bytes(b'changed after seed')
            try: ops.install()
            except ValueError as error:
                assert str(error)=='seed native bundle content differs from its descriptor',error
            else: raise AssertionError('install accepted changed native bundle')
            assert fixture.runtime_bytes()==before and not (fixture.stage/'InstalledArchive').exists()
            bundle.write_bytes(saved)
        ops.install()
        assert ops.verify_runtime()=='installed'
        print('valid seed and install passed; invalid installs refused before archive or runtime mutation')


if __name__=='__main__':
    if len(sys.argv)==2:
        exercise(pathlib.Path(sys.argv[1]))
    else:
        worker(pathlib.Path(sys.argv[1]),sys.argv[2],pathlib.Path(sys.argv[3]),sys.argv[4],sys.argv[5])
        if sys.argv[5]=='valid' and sys.argv[2]=='holdout':
            sys.exit(2)
