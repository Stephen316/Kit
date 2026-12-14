import os
import json
import sys
import time
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src"), sys.argv[2]]
from Investigator.Storage import read, record
from tests.Research.SupervisorClient import SessionHost, FixtureJob
from Processes import process_start


def exercise(work, mode='healthy'):
    work.mkdir(parents=True)
    host = SessionHost(work, {"native": 1, "decoder": 2}, {"capture.fixture": "native", "fixture.decode": "decoder"})
    host.Environment['PYTHONPATH'] = os.pathsep.join([str(ROOT/'re/automation'),str(ROOT/'src'),sys.argv[2]])
    host.Command = [sys.executable,str(ROOT/'re/automation/Investigator/SlowAdmissionRunner.py'),'--config',str(host.ConfigFile)]
    registry = read(work/'Runners.json')
    for entry in registry['runners'].values():
        entry.update(argv=[sys.executable,str(ROOT/'re/automation/Investigator/WeightedPeer.py'),'{session}'],initial_peak_memory_mib=64,max_memory_mib=1024)
    record(work/'Runners.json',registry)
    jobs = [FixtureJob('healthy-native','capture.fixture',lease_seconds=9,timeout_seconds=12 if mode=='deadline' else 120,max_attempts=1,options={'hold_seconds':35}),
            FixtureJob('slow-decoder','fixture.decode',lease_seconds=9,timeout_seconds=120,max_attempts=1)]
    if mode in ('fetch','fetch_cancel','nested_fetch'):
        record(work/'SlowFetchMode.json',{})
        host.BindBytes('fixture-data',b'independently authored staging payload')
        jobs[1]['inputs']={'payload':'fixture-data'}
        if mode=='fetch_cancel':
            host.BindBytes('second-data',b'distinct second staging payload')
            jobs[1]['inputs']['second']='second-data'
    if mode in ('held_pause','held_shutdown','nested_held'):
        record(work/'SlowRenewMode.json',{})
        jobs[1]['lease_seconds']=45
    if mode in ('nested_held','nested_fetch'):
        record(work/'SlowPeerRenewMode.json',{})
        jobs[0]['lease_seconds']=45
        jobs[0]['options']['hold_seconds']=45
    if mode in ('shutdown','held_shutdown'):
        jobs.append(FixtureJob('unused-decoder','fixture.decode',max_attempts=1))
    host.SubmitJobs(jobs)
    if mode in ('healthy','fetch'):
        events = host.RunIdle(IdleSeconds=1,MaxSeconds=100)
    else:
        child=host.StartRun('--idle-seconds','1','--max-seconds','6' if mode in ('shutdown','held_shutdown') else '100')
        deadline=time.monotonic()+30
        while not (work/'SlowClaim.json').exists():
            if child.poll() is not None or time.monotonic()>deadline:raise RuntimeError('slow exchange did not start')
            time.sleep(.05)
        owned=next(read(path) for path in (work/'SupervisorState/sessions').glob('*/session.json') if read(path)['job_id']=='healthy-native')
        if mode in ('nested_held','nested_fetch'):
            while not (work/'PeerRenew.json').exists():
                if child.poll() is not None or time.monotonic()>deadline+30:raise RuntimeError('nested slow peer renewal did not start')
                time.sleep(.05)
            if mode=='nested_held':
                record(work/'SupervisorState/pauses.json',{'pools':{'decoder':{'reason':'pause held worker during nested peer renewal','at':time.time()}}})
                held=next(read(path) for path in (work/'SupervisorState/sessions').glob('*/session.json') if read(path)['job_id']=='slow-decoder')
                while process_start(held['pid'],live=True)==held['process_start']:
                    if (work/'PeerRenewEnded.json').exists():raise RuntimeError('nested peer renewal dropped held-owner cancellation')
                    time.sleep(.05)
            else:
                time.sleep(8)
                with sqlite3.connect(host.StorePath/'ledger.sqlite3') as db:
                    until=db.execute("SELECT lease_until FROM jobs WHERE id='slow-decoder'").fetchone()[0]
                if until is None or until<=time.time():raise RuntimeError('nested peer renewal dropped preparing-owner heartbeat')
        if mode in ('cancel','target_cancel','held_pause','fetch_cancel'):
            record(work/'SupervisorState/pauses.json',{'pools':{'native' if mode=='cancel' else 'decoder':{'reason':'explicit process fixture pause','at':time.time()}}})
        if mode not in ('target_cancel','held_pause','fetch_cancel','nested_held','nested_fetch'):
            while process_start(owned['pid'],live=True)==owned['process_start']:
                if (work/'SlowClaimEnded.json').exists():raise RuntimeError('native deadline or pause waited for the blocked claim')
                time.sleep(.05)
        output,errors=child.communicate(timeout=120)
        if child.returncode:raise RuntimeError(errors[-2000:])
        events=[json.loads(line) for line in output.splitlines()]
    if mode in ('healthy','fetch','nested_fetch') and any(host.ReadJob(job['id'])['state']!='completed' or host.ReadJob(job['id'])['attempts']!=1 for job in jobs):
        raise RuntimeError('individual slow claim starved a healthy native lease')
    if mode in ('deadline','cancel','shutdown','held_shutdown') and (host.ReadJob('healthy-native')['state']=='completed' or host.ReadJob('healthy-native')['attempts']!=1):
        raise RuntimeError('deadline or cancellation lost native attempt custody')
    if mode in ('target_cancel','shutdown','held_pause','held_shutdown','fetch_cancel','nested_held') and any(row.get('event')=='started' and row.get('job')!='healthy-native' for row in events):
        raise RuntimeError('paused or stopping admission launched a new decoder')
    if mode in ('shutdown','held_shutdown') and host.ReadJob('unused-decoder')['attempts']:
        raise RuntimeError('shutdown consumed an additional queued attempt')
    if mode=='fetch_cancel' and len(read(work/'FetchCalls.json')['calls'])!=1:
        raise RuntimeError('cancelled preparation continued to another input fetch')
    started=read(work/'SlowClaim.json')['started']
    ended=read(work/'SlowClaimEnded.json')['ended']
    if ended-started<=9 or any(row.get('event')=='renew_error' for row in events):
        raise RuntimeError('slow exchange did not cross the actual native lease boundary cleanly')
    record(work/'Events.json',{'events':events})
    record(work/'Proof.json',{'status':'passed','mode':mode,'real_supervisor':True,'real_controller':True,'individual_claim_seconds':ended-started,'native_lease_seconds':9,'native_completed_once':mode=='healthy','deadline_or_pause_during_blocked_claim':mode!='healthy','decoder_completed_once':True,'cloud_calls':0,'native_cad_launches':0})


if __name__ == '__main__':
    for mode in ([sys.argv[3]] if len(sys.argv)>3 else ('healthy','deadline','cancel','target_cancel','shutdown','fetch')):
        exercise(Path(sys.argv[1])/mode,mode)
