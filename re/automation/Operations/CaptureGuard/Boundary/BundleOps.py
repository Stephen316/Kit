import argparse
import contextlib
import datetime
import hashlib
import json
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid

STAGE = pathlib.Path(__file__).resolve().parent
RUNTIME = STAGE.parent.parent
HOME = RUNTIME.parent
MANIFEST = json.loads((STAGE/'Manifest.json').read_bytes())
SOURCE = STAGE/'Source'
sys.path[:0] = [str(SOURCE/'re/automation/Operations/CaptureGuard'),str(SOURCE/'re/automation'),str(SOURCE/'src')]
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from SeedNativeEvidence import verify_native
from CaptureAdmission import Snapshot
from CustodyBoundary import BoundaryMutex, open_attempts
from ParallelHost import ParallelHost
from KnownWer import Record
from MemoryAdmission import ProjectMemory
import win32com.client

DRAIN_REASON = 'reviewed combined candidate admission only drain'
ROLLBACK_MODULES = ('ParallelHost.py','HostJournal.py','HostRecovery.py','HostReclassify.py','KnownWer.py','MemoryAdmission.py','WerEvents.ps1','PassingSuccessor.py')
GUARD_SCRIPTS = ('RunGuardRestored.py','GuardCombined.py','CustodyLauncher.py')


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def stamp():
    return now().strftime('%Y%m%dT%H%M%S%fZ')+'-'+uuid.uuid4().hex[:12]


def write(path, value):
    path=pathlib.Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as output:
        json.dump(value,output,indent=2)


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def status_copy():
    target=STAGE/'StatusCopies'/('Status.'+stamp()+'.json')
    target.parent.mkdir(exist_ok=True)
    subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',str(STAGE/'CopyStatus.ps1'),str(RUNTIME/'Status.json'),str(target)],check=True)
    return json.loads(target.read_bytes()),target


def processes():
    wmi=win32com.client.GetObject('winmgmts:root/cimv2')
    return [dict(pid=int(p.ProcessId),name=str(p.Name).lower(),command=str(p.CommandLine or ''),created=str(p.CreationDate))
        for p in wmi.ExecQuery("SELECT ProcessId,Name,CommandLine,CreationDate FROM Win32_Process WHERE Name='python.exe' OR Name='SLDWORKS.exe'")]


def memory():
    wmi=win32com.client.GetObject('winmgmts:root/cimv2')
    return int(next(iter(wmi.ExecQuery('SELECT FreePhysicalMemory FROM Win32_OperatingSystem'))).FreePhysicalMemory)*1024


def cim_time(value):
    local=datetime.datetime.strptime(value[:21],'%Y%m%d%H%M%S.%f')
    return (local-datetime.timedelta(minutes=int(value[21:]))).replace(tzinfo=datetime.timezone.utc)


def create(command, directory):
    wmi=win32com.client.GetObject('winmgmts:root/cimv2')
    process=wmi.Get('Win32_Process')
    parameters=process.Methods_('Create').InParameters.SpawnInstance_()
    parameters.Properties_.Item('CommandLine').Value=command
    parameters.Properties_.Item('CurrentDirectory').Value=str(directory)
    before=now()
    result=process.ExecMethod_('Create',parameters)
    after=now()
    code=int(result.Properties_.Item('ReturnValue').Value)
    if code!=0:
        raise RuntimeError('Win32_Process.Create returned '+str(code))
    pid=int(result.Properties_.Item('ProcessId').Value)
    rows=list(wmi.ExecQuery('SELECT ProcessId,CommandLine,CreationDate FROM Win32_Process WHERE ProcessId='+str(pid)))
    if len(rows)!=1:
        raise RuntimeError('created process '+str(pid)+' is not observable for identity verification')
    created=cim_time(str(rows[0].CreationDate))
    observed=str(rows[0].CommandLine or '')
    if not before-datetime.timedelta(seconds=2)<=created<=after+datetime.timedelta(seconds=2):
        raise RuntimeError('created process creation time does not match this launch')
    if observed!=command:
        raise RuntimeError('created process command line differs from the launch command')
    return dict(return_value=code,pid=pid,created=str(rows[0].CreationDate),created_utc=created.isoformat(),command=observed,directory=str(directory))


def verify_bundle():
    assert subprocess.check_output(['git','-C',str(SOURCE),'rev-parse','HEAD'],text=True).strip()==MANIFEST['candidate_pin'],'candidate source pin changed'
    assert not subprocess.check_output(['git','-C',str(SOURCE),'status','--porcelain','--untracked-files=no'],text=True).strip(),'candidate source changed'
    for relative,pin in MANIFEST['bundle_files'].items():
        assert sha256(STAGE/relative)==pin,'bundle artifact changed '+relative


def deployment_state():
    if any((STAGE/'Rollbacks').glob('*/Receipt.json')):return 'rolled_back'
    if (STAGE/'InstallationReceipt.json').exists():return 'installed'
    return 'staged'


def expected_runtime(state):
    expected={}
    for name,item in MANIFEST['runtime_files'].items():
        if state=='installed':expected[name]=item['new_sha256']
        elif state=='staged':expected[name]=item['old_sha256']
        elif name=='GuardCombined.py':expected[name]=sha256(STAGE/'RollbackGuard.py')
        elif name in ROLLBACK_MODULES:expected[name]=item['new_sha256']
        elif item['old_sha256'] is not None:expected[name]=item['old_sha256']
    return expected


def verify_runtime():
    state=deployment_state()
    for name,pin in expected_runtime(state).items():
        path=RUNTIME/name
        if pin is None:
            assert not path.exists(),'unexpected live dependency '+name
        else:
            assert path.exists() and sha256(path)==pin,'live runtime drift '+name
    if state=='staged':assert sha256(RUNTIME/'ParallelHostFallback.json')==MANIFEST['fallback_sha256'],'fallback changed since review'
    if (RUNTIME/'Stop.json').exists():
        stop=json.loads((RUNTIME/'Stop.json').read_bytes())
        assert stop.get('candidate') in MANIFEST['accepted_stop_candidates'],'unreviewed stop sentinel owner'
        assert stop.get('reason')==DRAIN_REASON,'stop sentinel reason changed'
    return state


def verify():
    verify_bundle()
    return verify_runtime()


def cooperative(source):
    source=pathlib.Path(source)
    supervisor=source/'re/automation/Supervisor.py'
    return (source/'re/automation/Operations/CaptureGuard/CaptureAdmission.py').is_file() and supervisor.is_file() and 'CaptureAdmission import Admission' in supervisor.read_text(encoding='utf-8')


def boundary(*, candidate, settled=True):
    status,snapshot=status_copy()
    scripts=[str(RUNTIME/name).lower() for name in GUARD_SCRIPTS]
    active=[p for p in processes() if p['name']=='sldworks.exe' or 'RunFeatureCatalogue.py' in p['command']
        or any(script in p['command'].lower() for script in scripts)]
    assert not active,'native process supervisor or guard still owns the boundary'
    if settled:
        assert status.get('status')=='settled' and 'operator stopped admission' in status.get('reason',''),'guard did not stop naturally through admission drain'
    assert open_attempts(HOME,status['cohorts'])==0,'open attempts remain'
    for entry in status['cohorts']:
        for name,pin in entry['hashes'].items():
            assert sha256(pathlib.Path(entry['run'])/name)==pin,'sealed bytes changed'
    if candidate:
        deployment=json.loads((RUNTIME/'CombinedDeployment.json').read_bytes())
        roots={row['name']:row['source_root'] for row in deployment.get('cohorts',[]) if row.get('source_root')}
        for entry in status['cohorts']:
            if entry.get('historical') or cooperative(entry.get('source_root',roots.get(entry['name'],deployment['source_root']))):continue
            pending=Snapshot(entry['run'])['pending']
            assert not pending,'noncooperative cohort '+entry['name']+' retains '+str(len(pending))+' pending or queued capture batches; candidate startup would refuse it'
    return status,snapshot


@contextlib.contextmanager
def custody(*, candidate, settled=True):
    launcher=BoundaryMutex('Local\\KitResearchGuardLauncher')
    oracle=BoundaryMutex('Local\\KitResearchControllerOracle')
    try:
        assert launcher.acquire(),'another launcher owns custody'
        assert oracle.acquire(),'oracle is busy'
        state,snapshot=boundary(candidate=candidate,settled=settled)
        yield state,snapshot,oracle
    finally:
        oracle.close();launcher.close()


def reclassify(policy, directory, budget):
    record=Record(STAGE/'Reclassification.json')
    current=json.loads((pathlib.Path(directory)/'ParallelHostFallback.json').read_bytes())
    if current.get('kind')=='historical_host_reclassification' and current.get('reclassification_receipt')==record:
        return current
    return ParallelHost(policy,directory).reclassify(record,free_memory_bytes=memory(),budget=budget)


def precheck_reclassification(policy, fallback, budget):
    assert ProjectMemory(memory(),1,budget)['admitted'],'fresh memory does not admit even one native worker'
    with tempfile.TemporaryDirectory(dir=STAGE) as scratch:
        shutil.copyfile(fallback,pathlib.Path(scratch)/'ParallelHostFallback.json')
        return reclassify(policy,scratch,budget)


def canary():
    from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
    assert verify()=='staged','canary requires the staged runtime'
    with custody(candidate=True) as (state,snapshot,oracle):
        deployment=json.loads((RUNTIME/'CombinedDeployment.json').read_bytes())
        working=pathlib.Path(tempfile.mkdtemp(prefix='CanaryHostState-',dir=STAGE))
        shutil.copyfile(RUNTIME/'ParallelHostFallback.json',working/'ParallelHostFallback.json')
        reclassify(deployment['generated_host_policy'],working,deployment['memory_admission'])
        host=ParallelHost(deployment['generated_host_policy'],working)
        host_path,host_record=host.select(free_memory_bytes=memory(),budget=deployment['memory_admission'])
        assert host_path is not None,'canary memory admission refused'
        cases=[ValidateSolid(case) if case['recipe']=='P02' else CompileRecipe(case) for case in json.loads((STAGE/'CanaryCases.json').read_bytes())]
        output=HOME/('BoundaryCanary-'+MANIFEST['candidate_pin'][:9])
        assert not output.exists(),'canary output already exists preserve and review it'
        oracle.release()
        reports=RunSolidBatch(cases,output,json.loads(host_path.read_bytes()),MANIFEST['candidate_pin'])
        result=dict(source_pin=MANIFEST['candidate_pin'],host=host_record,report=reports,
            accepted=sum('native_rejection' not in row for row in reports),rejected=sum('native_rejection' in row for row in reports))
        write(STAGE/'CanaryResult.json',result)
        check_canary_reports(result)
        write(STAGE/'CanaryAccepted.json',dict(source_pin=MANIFEST['candidate_pin'],result=Record(STAGE/'CanaryResult.json'),host=host_record))


def check_canary_reports(evidence):
    reports=evidence['report']
    from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    from Records import digest
    intended=[ValidateSolid(item) if item['recipe']=='P02' else CompileRecipe(item)
              for item in json.loads((STAGE/'CanaryCases.json').read_bytes())]
    if (len({digest(case) for case in intended})!=12 or
        sorted(digest(row['case']) for row in reports)!=sorted(digest(case) for case in intended) or
        any(row.get('verification_mode')!='fresh_process' for row in reports)):
        raise ValueError('canary lacks exact fresh-process case coverage')
    if len(reports)!=12 or evidence['accepted']!=12 or evidence['rejected']!=0 or any('native_rejection' in row for row in reports):
        raise ValueError('canary result failed acceptance')


def accepted_canary():
    accepted=json.loads((STAGE/'CanaryAccepted.json').read_bytes())
    result_path=STAGE/'CanaryResult.json'
    raw=result_path.read_bytes()
    result_record=dict(path=str(result_path.absolute()),sha256=hashlib.sha256(raw).hexdigest())
    evidence=json.loads(raw)
    host=evidence['host']
    if accepted != dict(source_pin=MANIFEST['candidate_pin'],result=result_record,host=host) or evidence['source_pin'] != MANIFEST['candidate_pin']:
        raise ValueError('canary acceptance receipt differs from the staged result')
    check_canary_reports(evidence)
    if Record(host["path"]) != host:
        raise ValueError("accepted canary host changed")
    return result_record,host


SEEDS = (('qualification','SeedQualification.json'),('holdout','SeedHoldout.json'))
SEALED = ('AuthoringPlan.json','AuthoringRun.json','Supervisor.json','Registry.json','SolidWorksHost.json','AuthoringSubmissions.json')


def record_seed_exit(run,mode,exit_code):
    write(run/'SeedWorkerExit.json',dict(run=run.name,mode=mode,source_pin=MANIFEST['candidate_pin'],
        exit_code=exit_code,report=Record(run/'CatalogueResult.json')))


def seed_entry(run,mode,filename,host,receipt):
    from InferenceGrid.Authoring.ReadCases import MakeCase
    from KnownWer import ReadRegular
    from PassingSuccessor import CompletedRows, ReadObject
    from Records import digest

    pin=MANIFEST['candidate_pin']
    inputs=json.loads(ReadRegular(STAGE/filename))['cases']
    expected={}
    for item in inputs:
        selection=MakeCase('solidworks',item['feature'],item,mode,Required=True)
        if item['application']!='solidworks':
            raise ValueError('seed requires solidworks cases')
        expected['solidworks:'+selection['case']['id']]=selection
    selections=list(expected.values())
    plan=json.loads(ReadRegular(run/'AuthoringPlan.json'))
    if len(inputs)!=6 or len(expected)!=6 or plan['samples']!=expected or plan['mode']!=mode or plan['source_revision']!=pin or plan['inputs_sha256']!=digest([pin,mode,selections]):
        raise ValueError('seed plan differs from intended six cases or source')
    exit_bytes=ReadRegular(run/'SeedWorkerExit.json')
    worker=json.loads(exit_bytes)
    report_path=run/'CatalogueResult.json'
    report_bytes=ReadRegular(report_path)
    report_pin=hashlib.sha256(report_bytes).hexdigest()
    exit_code=worker['exit_code']
    if type(exit_code) is not int or worker!=dict(run=run.name,mode=mode,source_pin=pin,
        exit_code=exit_code,report=dict(path=str(report_path.absolute()),sha256=report_pin)):
        raise ValueError('seed worker receipt differs from cohort or catalogue report')
    report=json.loads(report_bytes)
    samples=report['samples']
    if ((exit_code,report['status']) not in {(0,'completed'),(2,'coverage_incomplete')} or
        report['plan_sha256']!=plan['inputs_sha256'] or report['supervisor_failures']!=[] or
        set(samples)!=set(expected) or report['native_verified_samples']!=6 or
        any(row['native_verified'] is not True or row['status'] not in {'read','decode_unresolved'} for row in samples.values())):
        raise ValueError('seed requires settled catalogue results and six native verified samples')
    configured=json.loads(ReadRegular(run/'SolidWorksHost.json'))
    accepted_host=json.loads(ReadRegular(host['path']))
    if any(configured.get(key)!=value for key,value in accepted_host.items()) or set(configured)-set(accepted_host)-{'native_environment'}:
        raise ValueError('seed worker host differs from accepted host')
    ledger=run/'Store/ledger.sqlite3'
    if ledger.resolve(strict=True)!=ledger:
        raise ValueError('redirected seed ledger')
    conn=sqlite3.connect(ledger.as_uri()+'?mode=ro',uri=True,timeout=3)
    try:
        if conn.execute("SELECT COUNT(*) FROM jobs WHERE state IS NOT 'completed'").fetchone()[0]:
            raise ValueError('seed has incomplete jobs')
    finally:
        conn.close()
    cases={key:{k:v for k,v in row['case'].items() if k!='id'} for key,row in expected.items()}
    captured={}
    evidence=[]
    source_pins=ReadSolidPins(pin,SOURCE)
    for job,result_pin,raw in CompletedRows(run):
        definition=json.loads(raw)
        case_pin=definition['options']['cases_sha256']
        batch=ReadObject(run,case_pin)['samples']
        if definition['tool_version']!=pin or job!='catalogue-capture-batch:'+digest([plan['inputs_sha256'],case_pin]):
            raise ValueError('seed capture job differs from plan or source')
        result=ReadObject(run,result_pin)
        records=result['result']['records']
        if (result['result']['outcome']!='completed' or records['application']!='solidworks' or
            records['source_pins']!=source_pins or result['result']['artifacts']!=result['output_artifacts'] or
            set(records['cases'])!={item['sample'] for item in batch}):
            raise ValueError('seed lacks accepted native result records')
        report_pin=result['output_artifacts']['report']['sha256']
        rows=ReadObject(run,report_pin)['cases']
        if not batch or len(batch)!=len(rows):
            raise ValueError('seed capture report differs from job inputs')
        verify_native(run,SOURCE,configured,source_pins,definition,batch,rows,result)
        for sample,row in zip(batch,rows,strict=True):
            key=sample['sample']
            proof=records['cases'][key]
            if (proof.get('native_verified') is not True or proof.get('verification_mode')!='fresh_process' or
                'native_rejection' in proof or proof['case']!=sample['case'] or proof['bundle_artifact'] not in result['output_artifacts']):
                raise ValueError('seed case lacks positive native acceptance')
            if key in captured or sample['case']!=cases.get(key) or row['case']!=sample['case'] or row.get('verification_mode')!='fresh_process' or 'native_rejection' in row:
                raise ValueError('seed capture contains duplicate, substituted or unaccepted case')
            captured[key]=row['case']
        evidence.append(dict(job=job,result=result_pin,report=report_pin))
    if captured!=cases:
        raise ValueError('seed lacks exact completed capture coverage')
    return dict(name=run.name,run=str(run),source_root=str(SOURCE),source_pin=pin,historical=True,
        acceptance_evidence=True,sealed=True,started=True,settled=True,launches=[],generated_host=host,
        seed_mode=mode,canary_result=receipt,captures=evidence,worker_exit_code=exit_code,
        hashes={**{name:Record(run/name)['sha256'] for name in SEALED},'CatalogueResult.json':report_pin,
                'SeedWorkerExit.json':hashlib.sha256(exit_bytes).hexdigest()})


def checked_entries(state):
    receipt,host=accepted_canary()
    entries=json.loads((STAGE/'SeedEntries.json').read_bytes())
    if not isinstance(entries,list) or len(entries)!=2:
        raise ValueError('install requires qualification and holdout seeds')
    used={entry['name'] for entry in state['cohorts']}
    for entry,(mode,filename) in zip(entries,SEEDS,strict=True):
        name=entry['name']
        if not name.startswith('Run') or not name[3:].isascii() or not name[3:].isdigit() or name in used:
            raise ValueError('invalid or reused seed run')
        used.add(name)
        if entry!=seed_entry(HOME/name,mode,filename,host,receipt):
            raise ValueError('seed entry differs from sealed evidence')
    return entries


def seed():
    assert verify()=='staged','seed requires the staged runtime'
    with custody(candidate=True) as (state,snapshot,oracle):
        number=max(int(p.name[3:]) for p in HOME.glob('Run*') if p.is_dir() and p.name[3:].isdigit())+1
        entries=[]
        first_result=None
        for mode,filename in SEEDS:
            current_deployment=json.loads((RUNTIME/'CombinedDeployment.json').read_bytes())
            result_record,host=accepted_canary()
            import win32file
            if first_result is None:
                first_result=result_record
            elif first_result != result_record:
                raise ValueError('accepted canary result changed between cohorts')
            locked=win32file.CreateFile(host['path'],win32file.GENERIC_READ,win32file.FILE_SHARE_READ,None,win32file.OPEN_EXISTING,0,None)
            try:
                host_bytes=pathlib.Path(host['path']).read_bytes()
                if hashlib.sha256(host_bytes).hexdigest()!=host['sha256']:
                    raise ValueError('accepted canary host changed')
                canary_host=json.loads(host_bytes)
                decision=ProjectMemory(memory(),canary_host['desktop_workers'],current_deployment['memory_admission'])
                write(STAGE/'SeedAdmission'/(stamp()+'-'+mode+'.json'),decision)
                assert decision['admitted'],'seed host no longer preserves the installed measured reserve'
                run=HOME/('Run'+str(number).zfill(2));number+=1
                assert not run.exists(),'seed cohort already exists'
                command=[sys.executable,'-B',str(SOURCE/'re/automation/InferenceGrid/RunFeatureCatalogue.py'),'--directory',str(run),
                    '--batch-format','solidworks','--catalogue',str(SOURCE/'re/solidworks/PlannerCatalog/Sources/FeaturePlan.json'),
                    '--author-samples','--capture-mode',mode,'--authoring-grid','baseline','--authoring-cases',str(STAGE/filename),
                    '--solidworks-host',host['path'],'--native-ready','--workers','2','--reserved-memory-mib','6144','--max-seconds','86400']
                if not entries:
                    oracle.release()
                result=subprocess.run(command,cwd=SOURCE,stdin=subprocess.DEVNULL,capture_output=True,text=True)
            finally:
                locked.Close()
            (STAGE/(run.name+'.stdout.log')).write_text(result.stdout)
            (STAGE/(run.name+'.stderr.log')).write_text(result.stderr)
            record_seed_exit(run,mode,result.returncode)
            entries.append(seed_entry(run,mode,filename,host,result_record))
        write(STAGE/'SeedEntries.json',entries)


def routine_commands(fresh):
    from ParallelHost import PrepareCommand, ResumeCommand, RoutineHost
    directory=STAGE/'RoutineProof'
    run=directory/'Run'
    host,_=RoutineHost(directory,fresh)
    return [('prepare',PrepareCommand(SOURCE,run,'qualification',directory/'Cases.json',host)),
            ('resume',ResumeCommand(SOURCE,run,3600))]


def routine_record(fresh):
    from RoutineProof import evidence, read, require
    directory=STAGE/'RoutineProof'
    result=evidence(STAGE,SOURCE,MANIFEST['candidate_pin'],fresh)
    processes=[]
    for name,command in routine_commands(fresh):
        item=read(directory/(name+'.json'))
        expected=dict(command=command,exit_code=item['exit_code'],stdout=Record(directory/(name+'.stdout')),
                      stderr=Record(directory/(name+'.stderr')))
        require(item==expected and item['exit_code'] in ((0,1,2) if name=='prepare' else (0,2)),
                'routine process evidence differs')
        if name=='resume':
            outcome=read(directory/(name+'.stdout'))
            require(outcome['status'] in ('completed','coverage_incomplete'), 'routine resume failed')
        processes.append(item)
    return dict(result,processes=processes)


def accepted_routine():
    from RoutineProof import read, require
    accepted=read(STAGE/'RoutineAccepted.json')
    require(isinstance(accepted,dict) and accepted.get('candidate')==MANIFEST['candidate_pin'],
            'routine receipt belongs to a different candidate')
    _,fresh=accepted_canary()
    require(accepted==routine_record(fresh),'routine acceptance differs from sealed evidence')
    return Record(STAGE/'RoutineAccepted.json')


def routine():
    from CaptureAdmission import Publish
    from RoutineProof import read, require
    require(verify()=='staged','routine proof requires staged candidate')
    with custody(candidate=True) as (_,snapshot,oracle):
        _,fresh=accepted_canary()
        directory=STAGE/'RoutineProof'
        directory.mkdir()
        run=directory/'Run'
        write(directory/'Cases.json',dict(schema_version=1,cases=read(STAGE/'SeedQualification.json')['cases'][:1]))
        for name,command in routine_commands(fresh):
            if name=='resume':
                plan=json.loads((run/'AuthoringPlan.json').read_bytes())
                require(plan['source_revision']==MANIFEST['candidate_pin'] and len(plan['samples'])==1 and
                        plan['solidworks_batch_size']==1 and plan['solidworks_verification_mode']=='document_reopen',
                        'unexpected routine plan before resume')
                snapshot=Snapshot(run)
                require(len(snapshot['pending'])==1 and not snapshot['open_attempts'],'routine admission requires one pending capture')
                Publish(run,'capture',snapshot,'reserved bounded routine proof')
                oracle.release()
            with (directory/(name+'.stdout')).open('xb') as output,(directory/(name+'.stderr')).open('xb') as errors:
                process=subprocess.run(command,cwd=SOURCE,stdin=subprocess.DEVNULL,stdout=output,stderr=errors)
            write(directory/(name+'.json'),dict(command=command,exit_code=process.returncode,
                  stdout=Record(directory/(name+'.stdout')),stderr=Record(directory/(name+'.stderr'))))
            require(process.returncode in ((0,1,2) if name=='prepare' else (0,2)), 'routine command failed')
        require(oracle.acquire(),'oracle busy after routine exit')
        boundary(candidate=True)
        write(STAGE/'RoutineAccepted.json',routine_record(fresh))


def install():
    assert verify()=='staged','install requires the staged runtime'
    assert (STAGE/'CanaryAccepted.json').exists() and (STAGE/'SeedEntries.json').exists(),'regression canary and source bound seeds must pass first'
    with custody(candidate=True) as (state,snapshot,oracle):
        verify()
        routine_receipt=accepted_routine()
        seeds=checked_entries(state)
        deployment=json.loads((RUNTIME/'CombinedDeployment.json').read_bytes())
        precheck_reclassification(deployment['generated_host_policy'],RUNTIME/'ParallelHostFallback.json',deployment['memory_admission'])
        archive=STAGE/'InstalledArchive';archive.mkdir()
        names=list(MANIFEST['runtime_files'])+['CombinedDeployment.json','ParallelHostFallback.json','Stop.json']
        for name in names:
            if (RUNTIME/name).exists():shutil.copyfile(RUNTIME/name,archive/name)
        shutil.copyfile(snapshot,archive/'Status.json')
        old_root,old_pin=deployment['source_root'],deployment['source_pin']
        entries=[]
        for original in state['cohorts']:
            entry=dict(original);entry.setdefault('source_root',old_root);entry.setdefault('source_pin',old_pin)
            entry.pop('adopt_process',None)
            if entry.get('failed'):entry['historical']=True
            entries.append(entry)
        entries.extend(seeds)
        restored={key:value for key,value in state.items() if key not in ('cohorts','adopted_supervisors','custody','pid','started_at','updated_at','reason','status')}
        restored.update(source_root=str(SOURCE),source_pin=MANIFEST['candidate_pin'],pr_url=MANIFEST['pr_url'],status='running')
        deployment.update(source_root=str(SOURCE),source_pin=MANIFEST['candidate_pin'],pr_url=MANIFEST['pr_url'],cohorts=entries,restore_state=restored)
        write(STAGE/'CombinedDeployment.install.json',deployment)
        for name in MANIFEST['runtime_files']:
            shutil.copyfile(STAGE/'Files'/name,RUNTIME/name)
        shutil.copyfile(STAGE/'CombinedDeployment.install.json',RUNTIME/'CombinedDeployment.json')
        reclassify(deployment['generated_host_policy'],RUNTIME,deployment['memory_admission'])
        write(STAGE/'InstallationReceipt.json',dict(source_pin=MANIFEST['candidate_pin'],routine_proof=routine_receipt,
            files={name:Record(RUNTIME/name) for name in MANIFEST['runtime_files']},deployment=Record(RUNTIME/'CombinedDeployment.json'),fallback=Record(RUNTIME/'ParallelHostFallback.json')))
        (RUNTIME/'Stop.json').rename(archive/'Stop.Drained.json')


def start(rollback, snapshot, oracle):
    script=RUNTIME/('RunGuardRestored.py' if rollback else 'CustodyLauncher.py')
    command=subprocess.list2cmdline([sys.executable,'-u','-B',str(script),*([] if rollback else [str(RUNTIME)])])
    oracle.release()
    attempt=STAGE/'Launches'/(stamp()+('-rollback' if rollback else '-candidate'))
    attempt.mkdir(parents=True)
    write(attempt/'Intent.json',dict(command=command,directory=str(RUNTIME),state=deployment_state(),status=str(snapshot),at=now().isoformat()))
    try:
        result=create(command,RUNTIME)
    except Exception as error:
        write(attempt/'Result.json',dict(error=repr(error),at=now().isoformat()))
        raise
    write(attempt/'Result.json',dict(result,at=now().isoformat()))
    return result


def launch():
    assert verify()=='installed','launch requires the installed candidate runtime'
    with custody(candidate=True) as (state,snapshot,oracle):
        return start(False,snapshot,oracle)


def relaunch():
    state=verify()
    assert state in ('installed','rolled_back'),'relaunch requires an installed candidate or a completed rollback'
    assert not (RUNTIME/'Stop.json').exists(),'relaunch refuses while an admission drain sentinel is present'
    with custody(candidate=state=='installed',settled=False) as (status,snapshot,oracle):
        return start(state=='rolled_back',snapshot,oracle)


def archived_sentinels():
    return [*(STAGE/'Rollbacks').glob('*/Stop.Drained.json'),*(STAGE/'InstalledArchive').glob('Stop.Drained.json')]


def rollback_base(archive):
    base=STAGE/'RollbackBase'
    if base.exists():return base
    draft=STAGE/('RollbackBase.'+stamp()+'.next')
    draft.mkdir()
    for name in ('CombinedDeployment.json','ParallelHostFallback.json'):
        shutil.copyfile(archive/name if (archive/name).exists() else RUNTIME/name,draft/name)
    draft.rename(base)
    return base


def rollback():
    verify_bundle()
    with custody(candidate=False,settled=False) as (state,snapshot,oracle):
        archive=STAGE/'InstalledArchive'
        sentinel=RUNTIME/'Stop.json'
        if sentinel.exists():
            stop=json.loads(sentinel.read_bytes())
            assert stop.get('candidate') in MANIFEST['accepted_stop_candidates'] and stop.get('reason')==DRAIN_REASON,'unreviewed stop sentinel owner'
        else:
            assert archived_sentinels(),'rollback lacks its reviewed drain sentinel and archive'
        base=rollback_base(archive)
        assert sha256(base/'ParallelHostFallback.json')==MANIFEST['fallback_sha256'],'rollback base fallback differs from the reviewed original'
        prior=json.loads((base/'CombinedDeployment.json').read_bytes())
        precheck_reclassification(prior['generated_host_policy'],base/'ParallelHostFallback.json',prior['memory_admission'])
        sources={name:STAGE/'Old'/name for name,item in MANIFEST['runtime_files'].items() if item['old_sha256'] is not None}
        sources.update({name:STAGE/'Files'/name for name in ROLLBACK_MODULES})
        sources['GuardCombined.py']=STAGE/'RollbackGuard.py'
        sources['ParallelHostFallback.json']=base/'ParallelHostFallback.json'
        for name,path in sources.items():
            assert path.is_file(),'rollback source missing '+name
        entries=[]
        for item in state['cohorts']:
            entry=dict(item);entry.setdefault('source_root',prior['source_root']);entry.setdefault('source_pin',prior['source_pin'])
            entry.pop('adopt_process',None)
            if entry.get('failed'):entry['historical']=True
            entries.append(entry)
        restored={key:value for key,value in state.items() if key not in ('cohorts','adopted_supervisors','custody','pid','started_at','updated_at','reason','status')}
        restored.update(source_root=prior['source_root'],source_pin=prior['source_pin'],status='running')
        attempt=STAGE/'Rollbacks'/stamp()
        retained=attempt/'Retained';retained.mkdir(parents=True)
        for name in [*sources,'CombinedDeployment.json']:
            if (RUNTIME/name).exists():shutil.copyfile(RUNTIME/name,retained/name)
        write(attempt/'CombinedDeployment.json',dict(prior,cohorts=entries,restore_state=restored))
        if sentinel.exists():sentinel.rename(attempt/'Stop.Drained.json')
        for name,path in sources.items():
            shutil.copyfile(path,RUNTIME/name)
        shutil.copyfile(attempt/'CombinedDeployment.json',RUNTIME/'CombinedDeployment.json')
        fallback=reclassify(prior['generated_host_policy'],RUNTIME,prior['memory_admission'])
        write(attempt/'Receipt.json',dict(restored_pin=prior['source_pin'],deployment=Record(RUNTIME/'CombinedDeployment.json'),
            guard=Record(RUNTIME/'GuardCombined.py'),fallback=Record(RUNTIME/'ParallelHostFallback.json'),selected=fallback['selected'],
            reason='old source and operational bytes restored with reviewed pass-only successor selection and current counters'))
        return start(True,snapshot,oracle)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['verify','inspect','drain','canary','seed','routine','check-routine','install','launch','relaunch','rollback'])
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if args.action not in ('verify','inspect','check-routine') and not args.execute:parser.error('mutating operations require explicit --execute')
    if args.action=='verify':print('verified unarmed bundle and unchanged live runtime: '+verify())
    elif args.action=='check-routine':
        verify_bundle()
        print(json.dumps(accepted_routine()))
    elif args.action=='inspect':
        state,snapshot=status_copy();print(json.dumps(dict(status=state.get('status'),snapshot=str(snapshot),pending=state.get('pending_capture_batches'),deployment_state=deployment_state())))
    elif args.action=='drain':
        verify()
        if (RUNTIME/'Stop.json').exists():print('retained existing approved core drain sentinel')
        else:write(RUNTIME/'Stop.json',dict(reason=DRAIN_REASON,candidate=MANIFEST['candidate_pin']))
    else:print(json.dumps(dict(action=args.action,result={'canary':canary,'seed':seed,'routine':routine,'install':install,'launch':launch,'relaunch':relaunch,'rollback':rollback}[args.action]()),default=str))


if __name__=='__main__':
    main()
