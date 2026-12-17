import hashlib
import json
import pathlib
import sqlite3
import sys

from AutoGate import AutoGate
from CaptureAdmission import Admission, Publish, Snapshot
from CheckAutoGate import Put, Cases
from ParallelHost import ParallelHost

root=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(root))
from tests.Research.SupervisorClient import FixtureJob, SessionHost


def main(folder):
    folder.mkdir()
    run=folder/'Cohort';run.mkdir()
    harness=SessionHost(run,{'authoring-solidworks':1,'inference':1},
        {'capture.catalogue.solidworks.batch':'authoring-solidworks','catalogue.decode':'inference'})
    harness.SubmitJobs([FixtureJob('held','capture.catalogue.solidworks.batch'),
        FixtureJob('passing','capture.catalogue.solidworks.batch'),FixtureJob('decode','catalogue.decode')])
    connection=sqlite3.connect(run/'Store/ledger.sqlite3')
    try:
        before=dict(connection.execute('SELECT id,definition FROM jobs'))
        pin=connection.execute('SELECT definition_hash FROM jobs WHERE id=?',('held',)).fetchone()[0]
    finally:connection.close()
    held={'held':dict(definition_hash=pin,variants=['thin'],source='source-pin',reason='three distinct native rejections')}
    Publish(run,'capture',Snapshot(run),'mixed cohort per variant hold',held)
    args=('run','--catalogue-pause-file',str(run/'CataloguePause.json'),'--idle-seconds','1','--max-seconds','10')
    harness.RunCli(*args)
    assert harness.ReadJob('held')['attempts']==0
    assert harness.ReadJob('held')['state']=='queued'
    assert harness.ReadJob('passing')['state']=='completed'
    assert harness.ReadJob('decode')['state']=='completed'
    assert Admission(run)=='boundary'
    harness.RunCli(*args)
    assert harness.ReadJob('held')['attempts']==0
    Publish(run,'superseded',Snapshot(run),'only held variant batches remain',held)
    harness.SubmitJobs([FixtureJob('later-decode','catalogue.decode')])
    harness.RunCli(*args)
    assert harness.ReadJob('later-decode')['state']=='completed'
    connection=sqlite3.connect(run/'Store/ledger.sqlite3')
    try:
        after=dict(connection.execute('SELECT id,definition FROM jobs'))
        assert all(after[identity]==value for identity,value in before.items())
        assert connection.execute('SELECT COUNT(*) FROM attempts WHERE job_id=?',('held',)).fetchone()[0]==0
    finally:connection.close()
    policy=folder/'Policy';(policy/'Store').mkdir(parents=True)
    source='a'*40
    report=Put(policy,dict(cases=Cases('thin',True)+Cases('passing',False)))
    result=Put(policy,dict(output_artifacts=dict(report=dict(sha256=report))))
    connection=sqlite3.connect(policy/'Store/ledger.sqlite3')
    try:
        connection.executescript('CREATE TABLE jobs (id TEXT,kind TEXT,state TEXT,result TEXT,definition TEXT); CREATE TABLE attempts (ended REAL);')
        connection.execute('INSERT INTO jobs VALUES (?,?,?,?,?)',('done','capture.catalogue.solidworks.batch','completed',result,json.dumps(dict(tool_version=source))))
        for identity in ('held','passing'):
            connection.execute('INSERT INTO jobs VALUES (?,?,?,?,?)',(identity,'capture.catalogue.solidworks.batch','queued',None,'{}'))
        connection.commit()
    finally:connection.close()
    (policy/'AuthoringPlan.json').write_text(json.dumps(dict(samples={'bad':dict(case=dict(recipe='thin')),'good':dict(case=dict(recipe='passing'))})))
    (policy/'AuthoringSubmissions.json').write_text(json.dumps(dict(submissions=[dict(capture=['held'],samples=['bad']),dict(capture=['passing'],samples=['good'])])))
    guard=folder/'Guard';guard.mkdir()
    gate=AutoGate(guard,{})
    entry=dict(name='Policy',run=str(policy),source_pin=source,capture_gate=True)
    before_policy=(policy/'Store/ledger.sqlite3').read_bytes()
    assert not gate.boundary([entry],False)
    record=json.loads((policy/'CaptureAdmission.json').read_bytes())
    assert record['status']=='capture' and set(record['held_jobs'])=={'held'}
    assert not entry.get('superseded')
    assert (policy/'Store/ledger.sqlite3').read_bytes()==before_policy
    assert list((policy/'CaptureVariantHolds').glob('*.json'))
    assert gate.held_variants()[0]['variant']=='thin'
    assert not gate.eligible('passing','b'*40)
    hosts=folder/'Hosts';hosts.mkdir()
    policy_hosts={}
    for name,count in (('serial',1),('reduced',3),('parallel',5),('expanded',7)):
        path=hosts/(name+'.json')
        path.write_text(json.dumps(dict(desktop_workers=count,desktop_group_size=1,desktop_schedule='staggered',desktop_oracle_wait_seconds=1800,verification_mode='fresh_process')))
        policy_hosts[name]=dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (hosts/'ParallelHostFallback.json').write_text(json.dumps(dict(schema_version=3,selected=policy_hosts['serial'],incident_needs_repair=True,history=[])))
    gate.host_policy=ParallelHost(policy_hosts,hosts)
    gate.canaries=[dict(id='deferred-fix',source_pin=source)]
    budget=dict(schema_version=1,reserve_bytes=6*1024**3,per_worker_bytes=1024**3,sealed_wait_seconds=600,
        safety_numerator=5,safety_denominator=4,observations=[dict(group_peak_bytes=4*1024**3,concurrent_workers=5)])
    assert not gate.boundary([entry],False,free_memory_bytes=30*1024**3,budget=budget)
    assert Admission(policy)=='capture' and not gate.canary_states
    assert gate.events[-1]['kind']=='canary_deferred_for_memory_or_serial_probation'
    assert gate.acceptance.canary(source,['thin'],Cases('thin',False),{})['accepted']
    assert not gate.held_variants(source)
    print('passed mixed cohort held native jobs zero attempts passing native jobs and decoders continue sealed definitions unchanged across restart')


if __name__=='__main__':main(pathlib.Path(sys.argv[1]).absolute())
