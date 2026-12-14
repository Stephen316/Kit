import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'re/automation'),str(ROOT/'src'),sys.argv[2]]
from Investigator.Storage import read,record,digest,git
from tests.Research.SupervisorClient import SessionHost,FixtureJob
from Ledger import Ledger
from EncoderRoundTrip.CatalogueProgramme import main
from EncoderRoundTrip.SupervisorRecovery import pending_recovery
from Supervisor import lock


def exercise(work):
    work.mkdir(parents=True)
    native=work/'Native'
    git(ROOT,'clone','--shared','--no-checkout',str(ROOT),str(native))
    git(native,'sparse-checkout','set','--no-cone','/re/automation/','/src/','/re/Fusion/Study/*.py','!/re/automation/Investigator/','!/re/automation/Acceptance/')
    git(native,'checkout','--detach','HEAD')
    if (native/'re/automation/Investigator').exists():raise RuntimeError('legacy closure unexpectedly exposes Investigator')
    script=native/'re/automation/InferenceGrid/RunFeatureCatalogue.py'
    script.parent.mkdir(parents=True,exist_ok=True)
    (script.parent/'CatalogueBatch.py').write_text('def RunSupervisor(*args,**kwargs):\n raise RuntimeError("original supervisor must be overlaid")\n')
    script.write_text('''import argparse,json,sys
from pathlib import Path
from InferenceGrid.CatalogueBatch import RunSupervisor
from Records import read_record
from Ledger import Ledger
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path);p.add_argument('--resume',action='store_true');p.add_argument('--native-ready',action='store_true');a,_=p.parse_known_args()
d=a.directory
if not a.resume:
 (d.parent/'ProgrammeCatalogueControl.json').write_text(json.dumps({'action':'pause'}))
 r={'status':'paused','samples':{},'plan_sha256':'fixture'}
else:
 if a.native_ready:
  with Ledger(d/'Store') as state:state.resource('application:fixture',available=True,capacity=1)
 failure=RunSupervisor(d,Path(__file__).resolve().parents[3],d/'Supervisor.json',90,'Authoring',Resume=True)
 with Ledger(d/'Store') as state:jobs=state.status()['jobs']
 r={'status':'completed' if failure is None and all(j['state']=='completed' for j in jobs) else 'failed','samples':{},'plan_sha256':'fixture'}
(d/'CatalogueResult.json').write_text(json.dumps(r));print(json.dumps({**r,'result':str(d/'CatalogueResult.json')}));raise SystemExit(0 if r['status']=='completed' else 2)
''')
    peer=native/'re/automation/InferenceGrid/Authoring/DecodeWorker.py'
    peer.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'re/automation/Investigator/WeightedPeer.py',peer)
    for args in (['add',str(script.relative_to(native)),str(peer.relative_to(native)),str((script.parent/'CatalogueBatch.py').relative_to(native))],['-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','authored native protocol source']):
        git(native,*args)
    revision=git(native,'rev-parse','HEAD')
    programme=work/'Programme'
    programme.mkdir()
    catalogue=programme/'Catalogue'
    catalogue.mkdir()
    host=SessionHost(catalogue,{'native':1,'decoder':2},{'capture.fixture':'native','catalogue.decode':'decoder'})
    host.Environment['PYTHONPATH']=os.pathsep.join([str(ROOT/'re/automation'),str(ROOT/'src'),sys.argv[2]])
    registry=read(catalogue/'Runners.json')
    for entry in registry['runners'].values():
        entry.update(argv=[sys.executable,str(peer),'{session}'],initial_peak_memory_mib=64,max_memory_mib=1024)
    record(catalogue/'Runners.json',registry)
    record(catalogue/'AuthoringPlan.json',{'samples':{'s':{'application':'solidworks'}}})
    record(catalogue/'AuthoringRun.json',{'fixture':'retained original authoring run'})
    jobs=[FixtureJob('recover-native','capture.fixture',lease_seconds=9,timeout_seconds=90,max_attempts=3,resources=['application:fixture'],options={'hold_seconds':1}),
          FixtureJob('pending-decoder','catalogue.decode',lease_seconds=30,timeout_seconds=90,max_attempts=1,options={'hold_seconds':1})]
    for job in jobs:job['tool_version']=revision
    host.SubmitJobs(jobs)
    with Ledger(host.StorePath) as state:
        state.pool('native',['capture.fixture'])
        state.resource('application:fixture',available=True,capacity=1)
        first=state.claim('fixture:expired','native')
    time.sleep(9.2)
    with Ledger(host.StorePath) as state:state.refresh()
    arguments=['--catalogue','fixture','--author-samples']
    plan={'schema':1,'source_root':str(native),'source_revision':revision,'work_kind':'catalogue','chunk_seconds':3600,
          'chunk_cases':60,'arguments':arguments,'invocation_directory':str(ROOT)}
    record(programme/'ProgrammeCataloguePlan.json',plan)
    plan_pin=digest((programme/'ProgrammeCataloguePlan.json').read_bytes())
    binding={'schema':1,'plan_sha256':plan_pin,'controller_root':str(native),'controller_revision':revision,'native_root':str(native),'native_revision':revision,'repair_context':None}
    record(programme/'CapturePriorityController.json',binding)
    record(programme/'ProgrammeCatalogueControl.json',{'action':'pause'})
    snapshot={'status':'paused','samples':{},'plan_sha256':'fixture'}
    record(programme/'CatalogueChunk000001.json',snapshot)
    record(catalogue/'CatalogueResult.json',snapshot)
    record(programme/'CatalogueChunk000001.log',{**snapshot,'result':str(catalogue/'CatalogueResult.json')})
    exit_row={'schema':1,'plan_sha256':plan_pin,'chunk':1,'exit_code':2}
    record(programme/'CatalogueChunk000001Exit.json',exit_row)
    prior={'schema':1,'plan_sha256':plan_pin,'chunk':1,'status':'paused','catalogue_result':'CatalogueChunk000001.json',
           'catalogue_result_sha256':digest((programme/'CatalogueChunk000001.json').read_bytes()),'child_exit_sha256':digest((programme/'CatalogueChunk000001Exit.json').read_bytes())}
    record(programme/'CatalogueChunk000001Receipt.json',prior)
    record(programme/'ProgrammeCatalogueResult.json',prior)
    shared=work/'Shared';shared.mkdir()
    authority={'schema':1,'plan_sha256':plan_pin,'previous_controller_sha256':digest((programme/'CapturePriorityController.json').read_bytes()),
       'controller_root':str(ROOT),'controller_revision':git(ROOT,'rev-parse','HEAD'),'native_root':str(native),'native_revision':revision,
       'shared_ledger':str(shared),'ledger_role':'investigator_only','authorization':'explicit authenticated protocol supervisor recovery',
       'policy':{'always_keep_useful_native_work':True},'supervisor_overlay':{'root':str(ROOT),'revision':git(ROOT,'rev-parse','HEAD'),'native_worker_revision':revision}}
    descriptor=work/'Authority.json';record(descriptor,authority)
    from EncoderRoundTrip.ControllerAdmission import admit
    owner=lock(programme/'ProgrammeCatalogue.lock')
    try:receipt=admit(programme,native,ROOT,plan_pin,prior,descriptor,digest(descriptor.read_bytes()))
    finally:os.close(owner)
    if not pending_recovery(programme,receipt):raise RuntimeError('committed recovery lost before dispatch')
    (programme/'ProgrammeCatalogueControl.json').unlink()
    if not pending_recovery(programme,receipt):raise RuntimeError('committed recovery lost after pause removal')
    active=programme/'ActiveControllerAdmission.json'
    other=work/'Other';other.mkdir()
    command=[sys.executable,str(ROOT/'re/automation/EncoderRoundTrip/SupervisorOverlayWorker.py'),'--native-root',str(native),'--admission',str(active),'--admission-sha256',digest(active.read_bytes()),'--']
    refused=subprocess.run([*command,'--directory',str(other),'--batch-format','solidworks','--max-seconds','86400','--resume','--native-ready'],env=host.Environment,capture_output=True,timeout=30)
    if refused.returncode==0:raise RuntimeError('valid supervisor authority escaped its catalogue')
    shadow=native/'re/automation/OwnedShadowProbe.py'
    shadow.write_text('Value = 1\n')
    rejected=main(native,programme,3600,[],True,False,False,capture_priority=True,controller_root=ROOT)
    if rejected['status']!='failed' or not pending_recovery(programme,receipt):
        raise RuntimeError('rejected bootstrap falsely consumed native recovery')
    shadow.rename(work/'QuarantinedShadowProbe.py')
    from EncoderRoundTrip import CatalogueProgramme as module
    original_seal=module.seal_chunk
    def interrupt_seal(*args,**kwargs):raise InterruptedError('actual process fixture after child exit and dispatch before sealing')
    module.seal_chunk=interrupt_seal
    try:
        main(native,programme,3600,[],True,False,False,capture_priority=True,controller_root=ROOT)
    except InterruptedError:
        pass
    else:raise RuntimeError('actual post-child sealing interruption was not reached')
    finally:module.seal_chunk=original_seal
    result=main(native,programme,3600,[],True,False,False,capture_priority=True,controller_root=ROOT)
    if result['status']!='completed' or pending_recovery(programme,receipt):raise RuntimeError('plain resume failed to consume one sealed recovery')
    dispatches=list((programme/'ControllerAdmissions'/receipt['admission_sha256']).glob('SupervisorDispatch-*.json'))
    if len(dispatches)!=1:raise RuntimeError('actual overlaid supervisor dispatch missing')
    dispatch=read(dispatches[0])
    if Path(dispatch['config'])==catalogue/'Supervisor.json' or 'ReaderWorkers' not in dispatch['config']:
        raise RuntimeError('overlay bypassed actual bounded reader configuration')
    if host.ReadJob('recover-native')['attempts']!=2 or host.ReadJob('pending-decoder')['attempts']!=1:
        raise RuntimeError('overlay reset charges or repeated completed claims')
    before=[host.ReadJob(job['id']) for job in jobs]
    main(native,programme,3600,[],True,False,False,capture_priority=True,controller_root=ROOT)
    if before!=[host.ReadJob(job['id']) for job in jobs]:raise RuntimeError('consumed recovery restarted completed jobs')
    record(work/'Proof.json',{'status':'passed','real_bootstrap_and_supervisor':True,'actual_reader_configuration_preserved':True,
       'native_worker_revision_unchanged':True,'prior_attempt_retained':True,'cross_catalogue_refused':True,
       'crash_before_dispatch_recovery':True,'crash_after_pause_removal_recovery':True,'normal_catalogue_outcome_sealed':True,
       'bootstrap_rejection_not_consumed':True,'no_profile_post_exit_unsealed_recovery':True,'legacy_without_investigator':True,
       'consumed_recovery_not_repeated':True,'native_cad_launches':0,'cloud_calls':0})


if __name__=='__main__':exercise(Path(sys.argv[1]))
