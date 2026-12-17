import json
import os
import pathlib
import sqlite3
import subprocess
import sys

from AutoGate import AutoGate
from CustodyFiles import ProcessCreation
from CaptureAdmission import Admission

PIN = 'c' * 40


def Cohort(run):
    (run / 'Store').mkdir(parents=True)
    with sqlite3.connect(run / 'Store/ledger.sqlite3') as connection:
        connection.execute('CREATE TABLE jobs(id TEXT PRIMARY KEY,kind TEXT,state TEXT,result TEXT,definition TEXT)')
        connection.execute('CREATE TABLE attempts(id INTEGER PRIMARY KEY,ended REAL)')
        connection.execute('INSERT INTO jobs VALUES (?,?,?,?,?)', ('capture:a', 'capture.catalogue.solidworks.batch', 'queued', None, '{"tool_version":"' + PIN + '"}'))
    connection.close()
    (run / 'AuthoringPlan.json').write_text(json.dumps(dict(samples={'s1': dict(case=dict(recipe='passing'))})))
    (run / 'AuthoringSubmissions.json').write_text(json.dumps(dict(submissions=[dict(capture=['capture:a'], samples=['s1'])])))
    return dict(name='Cohort', run=str(run), source_pin=PIN, capture_gate=True)


def Record(states):
    observations = {'k' + str(index): dict(source=PIN, variant='passing', rejected=False, reason=None, report='r', job='j') for index in range(3)}
    return dict(schema_version=1, observations=observations, canaries=[], events=[], canary_states=states,
        exclusions={'thin': dict(reason='majority rejected', counts={}, report='r', source=PIN)})


def Main(directory):
    directory.mkdir(parents=True)
    passed = []
    dead = subprocess.Popen([sys.executable, '-B', '-c', 'pass'])
    dead.wait()
    states = {
        'dead-worker': dict(status='running', source=PIN, output=str(directory / 'DeadOutput'), variants=['thin'], worker=dict(pid=dead.pid, created=1)),
        'before-worker': dict(status='running', source=PIN, output=str(directory / 'BeforeOutput'), variants=['thin']),
        'unknown-creation': dict(status='running', source=PIN, output=str(directory / 'UnknownOutput'), variants=['thin'], worker=dict(pid=os.getpid(), created=None))}
    guard = directory / 'Guard'
    guard.mkdir()
    (guard / 'VariantAcceptance.json').write_text(json.dumps(Record(states)))
    gate = AutoGate(guard, dict(native_canaries=[]))
    for identity in states:
        state = gate.canary_states[identity]
        assert state['status'] == 'interrupted' and state['accepted'] is False, state
        receipt = json.loads(pathlib.Path(state['receipt']).read_bytes())
        assert receipt['kind'] == 'canary_interrupted' and receipt['id'] == identity
    saved = json.loads((guard / 'VariantAcceptance.json').read_bytes())
    assert all(row['status'] == 'interrupted' for row in saved['canary_states'].values())
    assert len(list((guard / 'CanaryInterruptions').glob('*.json'))) == 3
    passed.append('DeadAndUnstartedWorkersBecomeInterrupted')
    passed.append('MissingCreationTimeIsNotAlive')
    assert not gate.eligible('thin', PIN) and gate.eligible('passing', PIN)
    entry = Cohort(directory / 'Cohort')
    assert gate.boundary([entry], False) is False
    assert Admission(entry['run']) == 'capture'
    assert json.loads((pathlib.Path(entry['run']) / 'CaptureAdmission.json').read_bytes())['held_jobs'] == {}
    passed.append('InterruptedCanaryHoldsOnlyItsVariant')
    AutoGate(guard, dict(native_canaries=[]))
    assert len(list((guard / 'CanaryInterruptions').glob('*.json'))) == 3
    passed.append('InterruptionReceiptIsWrittenOnce')
    live = directory / 'Live'
    live.mkdir()
    (live / 'VariantAcceptance.json').write_text(json.dumps(Record({'live': dict(status='running', source=PIN, output=str(live / 'Output'), variants=['thin'],
        worker=dict(pid=os.getpid(), created=ProcessCreation(os.getpid())))})))
    gate = AutoGate(live, dict(native_canaries=[]))
    assert gate.canary_states['live']['status'] == 'running'
    entry = Cohort(directory / 'LiveCohort')
    gate.boundary([entry], False)
    assert Admission(entry['run']) == 'verification'
    passed.append('LiveCanaryWorkerStillHoldsBoundary')
    assert len(passed) == 5, passed
    print('passed 5 canary interruption scenarios: ' + ', '.join(passed))


if __name__ == '__main__':
    Main(pathlib.Path(sys.argv[1]))
