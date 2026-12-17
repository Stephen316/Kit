import hashlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys

from AutoGate import AutoGate
from CustodyFiles import ProcessCreation
from CaptureAdmission import Admission, Publish, Reports, Snapshot
from VariantAcceptance import VariantAcceptance

root = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root))
from tests.Research.SupervisorClient import FixtureJob, SessionHost


def Put(run, value):
    raw = json.dumps(value, sort_keys=True).encode()
    pin = hashlib.sha256(raw).hexdigest()
    target = run / 'Store/objects' / pin[:2] / pin
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return pin


def Cases(variant, rejected, count=3, offset=0):
    return [dict(case=dict(recipe=variant, parameters=dict(height_mm=index + 10 + offset), options={}), **(dict(native_rejection='measured geometry differs') if rejected else dict(verification_mode='fresh_process'))) for index in range(count)]


def Main(directory):
    directory.mkdir()
    process_root = directory / 'Supervisor'
    process_root.mkdir()
    harness = SessionHost(process_root, {'authoring-solidworks': 1, 'inference': 1}, {'capture.catalogue.solidworks.batch': 'authoring-solidworks', 'catalogue.decode': 'inference'})
    harness.SubmitJobs([FixtureJob('capture:a', 'capture.catalogue.solidworks.batch'), FixtureJob('capture:b', 'capture.catalogue.solidworks.batch'), FixtureJob('decode:a', 'catalogue.decode')])
    Publish(process_root, 'verification', Snapshot(process_root), 'scheduled canary')
    args = ('run', '--catalogue-pause-file', str(process_root / 'CataloguePause.json'), '--idle-seconds', '1', '--max-seconds', '30')
    harness.RunCli(*args)
    assert harness.ReadJob('decode:a')['state'] == 'completed'
    assert harness.ReadJob('capture:a')['attempts'] == 0
    assert harness.ReadJob('capture:b')['attempts'] == 0
    Publish(process_root, 'capture', Snapshot(process_root), 'release one batch')
    harness.RunCli(*args)
    states = [harness.ReadJob('capture:' + name)['state'] for name in ('a', 'b')]
    assert sorted(states) == ['completed', 'queued'], states
    assert Admission(process_root) == 'boundary'
    harness.RunCli(*args)
    assert [harness.ReadJob('capture:' + name)['state'] for name in ('a', 'b')] == states
    Publish(process_root, 'superseded', Snapshot(process_root), 'sealed queued capture retained')
    harness.SubmitJobs([FixtureJob('decode:b', 'catalogue.decode')])
    harness.RunCli(*args)
    assert harness.ReadJob('decode:b')['state'] == 'completed'

    run = directory / 'Cohort'
    (run / 'Store').mkdir(parents=True)
    pin = 'a' * 40
    rows = Cases('thin', True) + Cases('passing', False)
    report_pin = Put(run, dict(cases=rows))
    result_pin = Put(run, dict(output_artifacts=dict(report=dict(sha256=report_pin))))
    with sqlite3.connect(run / 'Store/ledger.sqlite3') as connection:
        connection.executescript('CREATE TABLE jobs (id TEXT,kind TEXT,state TEXT,result TEXT,definition TEXT); CREATE TABLE attempts (ended REAL);')
        connection.execute('INSERT INTO jobs VALUES (?,?,?,?,?)', ('done', 'capture.catalogue.solidworks.batch', 'completed', result_pin, json.dumps(dict(tool_version=pin))))
        connection.execute('INSERT INTO jobs VALUES (?,?,?,?,?)', ('queued', 'capture.catalogue.solidworks.batch', 'queued', None, '{}'))
        connection.execute('INSERT INTO attempts VALUES (NULL)')
    plan = dict(samples={'sample:a': dict(case=dict(recipe='thin')), 'sample:b': dict(case=dict(recipe='passing'))})
    (run / 'AuthoringPlan.json').write_text(json.dumps(plan))
    (run / 'AuthoringSubmissions.json').write_text(json.dumps(dict(submissions=[dict(capture=['queued'], samples=['sample:a'])])))
    entry = dict(name='Cohort', run=str(run), source_pin=pin, capture_gate=True)
    guard = directory / 'Guard'
    guard.mkdir()
    gate = AutoGate(guard, {})
    before = hashlib.sha256((run / 'Store/ledger.sqlite3').read_bytes()).hexdigest()
    gate.observe([entry])
    gate.observe([entry])
    assert gate.acceptance.table()['thin'] == dict(observed=3, accepted=0, rejected=3)
    assert not gate.eligible('thin', pin) and gate.eligible('passing', pin)
    assert not gate.boundary([entry], False) and not entry.get('superseded')
    assert Admission(run) == 'verification'
    assert hashlib.sha256((run / 'Store/ledger.sqlite3').read_bytes()).hexdigest() == before
    with sqlite3.connect(run / 'Store/ledger.sqlite3') as connection:
        connection.execute('UPDATE attempts SET ended=1')
    assert not gate.boundary([entry], True)
    assert gate.boundary([entry], False) and entry['superseded']
    assert Admission(run) == 'superseded'
    gate = AutoGate(guard, {})
    assert not gate.eligible('thin', pin)
    assert not gate.acceptance.canary(pin, ['thin'], Cases('thin', True), {})['accepted']
    assert not gate.acceptance.canary(pin, ['thin'], Cases('thin', False, 2), {})['accepted']
    assert not gate.acceptance.canary(pin, ['thin'], Cases('thin', False, 1) * 3, {})['accepted']
    assert gate.acceptance.canary(pin, ['thin'], Cases('thin', False), {})['accepted']
    assert gate.eligible('thin', pin) and not gate.eligible('thin', 'b' * 40)
    gate.acceptance.observe(dict(source=pin, report='later', job='later', cases=Cases('thin', True, offset=100)))
    assert not gate.eligible('thin', pin)
    source_pin = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    config = dict(id='refused-canary', source_root=str(root), source_pin=source_pin, fix_pins=[source_pin], host=str(directory / 'MissingHost.json'), host_sha256='0' * 64, cases=str(directory / 'MissingCases.json'), cases_sha256='0' * 64, variants=['thin'], output=str(directory / 'RefusedCanary'))
    gate.canaries = [config]
    assert not gate.boundary([entry], False, False)
    assert 'refused-canary' not in gate.canary_states
    assert not gate.boundary([entry], False)
    assert gate.canary_states['refused-canary']['status'] == 'completed'
    assert not gate.canary_states['refused-canary']['accepted']
    assert gate.canary_states['refused-canary']['evidence']['exit_code'] != 0
    gate.canary_states['running'] = dict(status='running', worker=dict(pid=os.getpid(), created=ProcessCreation(os.getpid())))
    entry.pop('superseded')
    (run / 'AuthoringSubmissions.json').write_text(json.dumps(dict(submissions=[dict(capture=['queued'], samples=['sample:b'])])))
    assert not gate.boundary([entry], False)
    assert Admission(run) == 'verification'
    gate.canary_states['running']['worker']['created'] += 1
    gate.canary_states['interrupted'] = dict(status='running')
    assert not gate.boundary([entry], False)
    assert gate.canary_states['running']['status'] == gate.canary_states['interrupted']['status'] == 'interrupted'
    assert Admission(run) == 'capture'
    report_path = run / 'Store/objects' / report_pin[:2] / report_pin
    report_path.write_bytes(b'changed')
    try:
        list(Reports(run, Snapshot(run)))
    except ValueError:
        pass
    else:
        raise AssertionError('tampered native evidence admitted')
    print('passed subprocess/filesystem admission, decoder continuity, batch handshake, restart, native/open-attempt boundary, supersession, distinct-case gate, canary acceptance/revocation, failed/interrupted canary custody and evidence tamper refusal')


if __name__ == '__main__':
    Main(pathlib.Path(sys.argv[1]).resolve())
