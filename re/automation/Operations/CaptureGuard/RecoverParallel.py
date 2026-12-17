import argparse
import datetime
import hashlib
import json
import pathlib
import shutil
import sqlite3
import subprocess

import win32com.client
from PatchParallel import PatchParallel
from SharedStatus import ReadStatus


def Sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def Recover(home, candidate, receipt_path):
    guard = home / 'RuntimeGuard'
    status = ReadStatus(guard / 'Status.json')
    deployment = json.loads((guard / 'CombinedDeployment.json').read_bytes())
    inventory = {int(p.ProcessId): dict(pid=int(p.ProcessId), parent=int(p.ParentProcessId),
                 created=str(p.CreationDate), command=str(p.CommandLine or ''), name=str(p.Name))
                 for p in win32com.client.GetObject('winmgmts:root/cimv2').ExecQuery(
                     'SELECT ProcessId,ParentProcessId,CreationDate,CommandLine,Name FROM Win32_Process')}
    assert status['pid'] == 17948 and status['status'] == 'failed' and status['reason'] == "KeyError('counts')"
    assert 17948 not in inventory and 33400 not in inventory
    assert not (guard / 'Stop.json').exists()
    original = (guard / 'GuardCombined.py').read_text()
    assert original == (candidate / 'GuardCombined.Before.py').read_text()
    patched = PatchParallel(original)
    prior_candidate = (candidate / 'GuardCombined.py').read_text()
    assert patched == prior_candidate.replace('    prioritize(entry)\n    entries.append(entry)',
        "    prioritize(entry)\n    entry['counts']=counts(entry)\n    entries.append(entry)", 1)
    policy = json.loads((candidate / 'CombinedDeployment.candidate.json').read_bytes())['generated_host_policy']
    from ParallelHost import ParallelHost
    ParallelHost(policy, guard)
    cohorts = status['cohorts']
    custody = []
    owners = {}
    ledger_evidence = {}
    for entry in cohorts:
        run = pathlib.Path(entry['run'])
        assert run.parent == home and not run.is_symlink() and not run.is_junction()
        root = entry.get('source_root', deployment['source_root'])
        pin = entry.get('source_pin', deployment['source_pin'])
        assert subprocess.check_output(['git', '-C', root, 'rev-parse', 'HEAD'], text=True).strip() == pin
        assert not subprocess.check_output(['git', '-C', root, 'diff', '--name-only', 'HEAD'], text=True).strip()
        for name, value in entry['hashes'].items():
            assert Sha(run / name) == value, (entry['name'], name)
        uri = 'file:' + str(run / 'Store/ledger.sqlite3').replace('\\', '/') + '?mode=ro'
        connection = sqlite3.connect(uri, uri=True, timeout=.2)
        try:
            rows = connection.execute('SELECT kind,state,COUNT(*) FROM jobs GROUP BY kind,state').fetchall()
            attempts = connection.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]
            jobs = [json.loads(row[0]) for row in connection.execute('SELECT definition FROM jobs')]
        finally:
            connection.close()
        digest = hashlib.sha256(json.dumps(jobs,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if 'job_definitions_sha256' in entry:
            assert digest == entry['job_definitions_sha256']
        ledger_evidence[entry['name']] = dict(states=rows, attempts=attempts, definitions_sha256=digest)
        live = [p for p in inventory.values() if 'RunFeatureCatalogue.py' in p['command'] and str(run).lower() in p['command'].lower()]
        assert len(live) <= 1
        entry.pop('adopt_process', None)
        if live:
            process = live[0]
            assert entry['launches'][-1]['pid'] == process['pid']
            assert entry['name'] == 'Run08' and process['pid'] == 45640 and process['parent'] == 17948
            owners[process['pid']] = entry['name']
            entry['adopt_process'] = {key: process[key] for key in ('pid','created','command')}
        elif entry['name'] != 'Run09':
            assert not any(kind.startswith('capture.') and state in ('queued','running','waiting_application') for kind,state,n in rows)
            entry['historical'] = True
        if entry['name'] == 'Run09':
            assert not entry['started'] and not entry['launches'] and attempts == 0
            assert rows == [('capture.catalogue.solidworks.batch','waiting_application',11),('catalogue.decode','waiting_evidence',128)]
            ledger_evidence[entry['name']]['case_file_sha256'] = Sha(pathlib.Path(entry['case_file']))
    for process in inventory.values():
        current = process['pid']
        chain = []
        while current in inventory and current not in chain and current not in owners:
            chain.append(current)
            current = inventory[current]['parent']
        owned = current in owners
        relevant = process['name'].lower() == 'sldworks.exe' or (str(home).lower() in process['command'].lower() and any(n in process['command'] for n in ('RunFeatureCatalogue.py','Supervisor.py','SolidBatchWorker.py')))
        if relevant:
            assert owned, ('unadopted live owner', process)
        if owned:
            custody.append(dict(process, chain=chain+[current]))
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    archive = guard / ('RecoveryParallel' + stamp)
    archive.mkdir()
    for path in guard.iterdir():
        if path.is_file() and path.name != 'Status.json':
            shutil.copyfile(path, archive / path.name)
    (archive / 'Status.json').write_text(json.dumps(status,indent=2))
    receipt = dict(task_id='B13-SW-GUARD-RECOVERY-PARALLEL-20261210', owner='guard recovery implementation sub-agent',
        at=stamp, archive=str(archive), custody=custody, ledger_evidence=ledger_evidence,
        original_progress_baselines={e['name']:e['launches'] for e in cohorts},
        preserved_refill_state={k:status[k] for k in ('next_case_counter','last_refill_completed','native_starts')},
        plan_hashes={e['name']:e['hashes'] for e in cohorts}, generated_host_policy=policy,
        successor_decision='Run09 remains next as sealed: zero attempts and unique reserved identities; no verified supersession protocol. Run10 and later select five workers unless startup/attachment fallback is recorded.',
        tests=['CheckRefill passed','CheckParallel passed'], pr_url='https://github.com/TryUniCAD/Kit/pull/568',
        original_guard_sha256=Sha(guard/'GuardCombined.py'), fixed_guard_sha256=hashlib.sha256(patched.encode()).hexdigest(),
        terminated_processes=[], ledgers_directly_edited=False, deployment_status='sealed; not started')
    for entry in cohorts:
        if 'adopt_process' in entry:
            (guard / (entry['name']+'.Adoption.json')).write_text(json.dumps(receipt,indent=2))
    deployment.update(cohorts=cohorts, restore_state=receipt['preserved_refill_state'],
                      generated_host_policy=policy, recovery_task=receipt)
    (guard/'CombinedDeployment.json').write_text(json.dumps(deployment,indent=2))
    for name in ('ParallelHost.py','SharedStatus.py'):
        shutil.copyfile(pathlib.Path(__file__).parent/name,guard/name)
    (candidate/'GuardCombined.py').write_text(patched,newline='\n')
    (guard/'GuardCombined.py').write_text(patched,newline='\n')
    receipt_path.write_text(json.dumps(receipt,indent=2))
    with (guard/'README.Combined.txt').open('a') as output:
        output.write('\nSTOPPED-GUARD RECOVERY '+stamp+'\nCounts initialized before generated cohort registration.\nArchive: '+str(archive)+'\nReceipt: '+str(receipt_path)+'\n'+receipt['successor_decision']+'\nRun07/Run08/Run09 sealed bytes and original progress baselines preserved.\n')
    print(json.dumps(dict(sealed=True,owners=owners,archive=str(archive),receipt=str(receipt_path))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--home',type=pathlib.Path,required=True)
    parser.add_argument('--candidate',type=pathlib.Path,required=True)
    parser.add_argument('--receipt',type=pathlib.Path,required=True)
    args = parser.parse_args()
    Recover(args.home,args.candidate,args.receipt)
