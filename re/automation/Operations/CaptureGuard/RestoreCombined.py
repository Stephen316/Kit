import ast
import datetime
import hashlib
import json
import pathlib
import shutil
import sqlite3
import subprocess
import sys

import win32com.client


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def counts(run):
    with sqlite3.connect('file:' + str(run / 'Store/ledger.sqlite3').replace('\\', '/') + '?mode=ro', uri=True, timeout=.2) as connection:
        return connection.execute('SELECT kind,state,COUNT(*) FROM jobs GROUP BY kind,state').fetchall()


home = pathlib.Path('D:/Cg27A')
guard = home / 'RuntimeGuard'
source = pathlib.Path(__file__).parent
status = json.loads((guard / 'Status.json').read_bytes())
deployment = json.loads((guard / 'CombinedDeployment.json').read_bytes())
candidate = json.loads((guard / 'Status.candidate.tmp').read_bytes())
wmi = win32com.client.GetObject('winmgmts:root/cimv2')
inventory = {int(item.ProcessId): item for item in wmi.ExecQuery('SELECT ProcessId,ParentProcessId,Name,CommandLine,CreationDate FROM Win32_Process')}
assert status['pid'] not in inventory, 'old guard remains alive'
assert status['pid'] == 16300 and candidate['reason'] == "PermissionError(13, 'Access is denied')", 'unexpected incident identity'
assert sha(guard / 'GuardCombined.py') == 'aa4d279847b150b8252064b9d69d914e2b55518c5d3f018df2e332ba05f89197', 'guard source changed'
assert not (guard / 'Stop.json').exists(), 'operator admission stop exists'
assert subprocess.check_output(['git', '-C', deployment['source_root'], 'rev-parse', 'HEAD'], text=True).strip() == deployment['source_pin']
run07 = next(entry for entry in status['cohorts'] if entry['name'] == 'Run07')
launcher = inventory[run07['launches'][-1]['pid']]
assert int(launcher.ProcessId) == 24960 and int(launcher.ParentProcessId) == 16300
assert 'RunFeatureCatalogue.py' in str(launcher.CommandLine) and str(home / 'Run07').lower() in str(launcher.CommandLine).lower()
adoption = {'pid': int(launcher.ProcessId), 'created': str(launcher.CreationDate), 'command': str(launcher.CommandLine)}
custody = []
for process_id, process in inventory.items():
    command = str(process.CommandLine or '')
    if str(process.Name).lower() == 'sldworks.exe' or (str(home).lower() in command.lower() and any(name in command for name in ('RunFeatureCatalogue.py', 'Supervisor.py', 'SolidBatchWorker.py'))):
        current = process_id
        chain = []
        while current in inventory and current not in chain and current != adoption['pid']:
            chain.append(current)
            current = int(inventory[current].ParentProcessId)
        assert current == adoption['pid'], ('unadopted native or supervisor owner', process_id, command)
        custody.append({'pid': process_id, 'parent': int(process.ParentProcessId), 'created': str(process.CreationDate), 'command': command, 'chain': chain + [current]})
run08 = json.loads((guard / 'Run08.receipt.json').read_bytes())
assert not run08['started'] and not run08['launches'] and run08['source_pin'] == deployment['source_pin']
assert sha(pathlib.Path(run08['case_file'])) == run08['case_file_sha256']
cohorts = status['cohorts'] + [run08]
ledger_states = {}
for entry in cohorts:
    run = pathlib.Path(entry['run'])
    assert run.parent == home and not run.is_symlink() and not run.is_junction()
    assert subprocess.check_output(['git', '-C', entry.get('source_root', deployment['source_root']), 'rev-parse', 'HEAD'], text=True).strip() == entry.get('source_pin', deployment['source_pin'])
    for name, value in entry['hashes'].items():
        assert sha(run / name) == value, (entry['name'], name, 'plan hash changed')
    rows = counts(run)
    ledger_states[entry['name']] = rows
    if entry['name'] not in ('Run07', 'Run08'):
        assert not any(state in ('queued', 'running', 'waiting_application') and kind.startswith('capture.') for kind, state, total in rows)
        entry['historical'] = True
        entry.pop('adopt_process', None)
    if entry['name'] == 'Run08':
        assert rows == [('capture.catalogue.solidworks.batch', 'waiting_application', 1), ('catalogue.decode', 'waiting_evidence', 3)], rows
        with sqlite3.connect('file:' + str(run / 'Store/ledger.sqlite3').replace('\\', '/') + '?mode=ro', uri=True, timeout=.2) as connection:
            jobs = [json.loads(row[0]) for row in connection.execute('SELECT definition FROM jobs')]
            assert connection.execute('SELECT COUNT(*) FROM attempts').fetchone()[0] == 0
        assert hashlib.sha256(json.dumps(jobs, sort_keys=True, separators=(',', ':')).encode()).hexdigest() == entry['job_definitions_sha256']
run07['adopt_process'] = adoption
stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
backup = guard / ('Restore' + stamp)
backup.mkdir()
for name in ('Status.json', 'Status.candidate.tmp', 'CombinedDeployment.json', 'GuardCombined.py', 'README.Combined.txt', 'Run08.receipt.json'):
    shutil.copyfile(guard / name, backup / name)
old_source = (guard / 'GuardCombined.py').read_text()
tree = ast.parse(old_source)
save = next(item for item in tree.body if isinstance(item, ast.FunctionDef) and item.name == 'save')
lines = old_source.splitlines(keepends=True)
lines[save.lineno - 1:save.end_lineno] = ["def save():\n    state['updated_at']=now()\n    PublishStatus(status_path,state)\n"]
patched = ''.join(lines)
patched = 'from PublishStatus import PublishStatus\nimport traceback\n' + patched
patched = patched.replace("files=['AuthoringPlan.json'", "state.update(deployment.get('restore_state',{}))\nfiles=['AuthoringPlan.json'", 1)
patched = patched.replace("except BaseException as error:\n    state.update", "except BaseException as error:\n    traceback.print_exc()\n    state.update", 1)
compile(patched, str(guard / 'GuardCombined.py'), 'exec')
deployment['cohorts'] = cohorts
deployment['restore_state'] = {key: status[key] for key in ('next_case_counter', 'last_refill_completed', 'native_starts')}
deployment['restore_task'] = {'task_id': 'B13-SW-GUARD-RESTORE-20261210', 'owner': 'guard restore implementation sub-agent', 'at': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'backup': str(backup), 'adopted_supervisor': adoption, 'successor': 'Run08', 'predecessor': 'Run07', 'no_progress_rule': status['no_progress_rule']}
run08['registration'] = {'status': 'queued', 'mechanism': 'fresh identity-bound supported guard adoption after confirmed guard exit', 'predecessor': 'Run07', 'adoption_receipt': str(guard / 'Run07.Adoption.json')}
receipt = {**deployment['restore_task'], 'custody': custody, 'ledger_states': ledger_states, 'plan_hashes': {entry['name']: entry['hashes'] for entry in cohorts}, 'launch_before_preserved': run07['launches'][-1]['before'], 'source_pin': deployment['source_pin'], 'guard_original_sha256': sha(guard / 'GuardCombined.py'), 'publisher_sha256': sha(source / 'PublishStatus.py'), 'guard_repaired_sha256': hashlib.sha256(patched.encode()).hexdigest(), 'ledgers_directly_edited': False, 'capture_processes_terminated': []}
(guard / 'Run07.Adoption.json').write_text(json.dumps(receipt, indent=2))
shutil.copyfile(source / 'PublishStatus.py', guard / 'PublishStatus.py')
(guard / 'GuardCombined.py').write_text(patched, newline='\n')
(guard / 'CombinedDeployment.json').write_text(json.dumps(deployment, indent=2))
(guard / 'RunGuardRestored.py').write_text("import pathlib,runpy,sys\nguard=pathlib.Path(__file__).parent\nsys.stdout=(guard/'GuardCombined.stdout.log').open('a',buffering=1)\nsys.stderr=(guard/'GuardCombined.stderr.log').open('a',buffering=1)\nrunpy.run_path(str(guard/'GuardCombined.py'),run_name='__main__')\n")
(backup / 'GuardPatched.py').write_text(patched, newline='\n')
(backup / 'RestorePrepared.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps({'prepared': True, 'backup': str(backup), 'adoption': adoption, 'cohorts': [entry['name'] for entry in cohorts], 'source_pin': deployment['source_pin'], 'publisher_sha256': receipt['publisher_sha256']}, indent=2))
