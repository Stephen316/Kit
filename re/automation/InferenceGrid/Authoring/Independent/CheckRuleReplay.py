# SPDX-License-Identifier: MIT
"""Replay the real midplane rule on real parts, then damage each thing the replay depends on."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
from WorkingFiles import Run
FIXTURES = ROOT / 're/solidworks/CatalogueEndModes/Fixtures'
OTHER = ROOT / 're/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT'


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    folder = ROOT / 're/automation/Acceptance/SecondFamilyMidplane'
    chain = subprocess.run([sys.executable, '-B', str(HERE / 'RunRuleChain.py'), '--record', str(folder / 'Knowledge.json'), '--evaluations', str(folder),
                            '--store', str(root / 'rules'), '--prepare', '--reader-root', str(args.reader_root), '--evidence-level', 'disclosed_disjoint'],
                           capture_output=True, text=True)
    require(chain.returncode == 0, 'rule chain: ' + chain.stderr)
    knowledge = json.loads(chain.stdout)['knowledge_sha256']
    parts = {n: FIXTURES / (n + '.SLDPRT') for n in ('Baseline', 'HeldDepth', 'Inclined')} | {'Blind': OTHER}
    (root / 'read').mkdir()
    Run(list(parts.values()), root / 'read', dict(root=str(args.reader_root), revision=args.reader_revision))
    read = root / 'read/Output'
    index = json.loads((read / 'Documents.json').read_bytes())

    def replay(name, label, *extra, store=root / 'rules/Knowledge', source=None, folder=read, wait=True, env=None, level=('--evidence-level', 'disclosed_disjoint')):
        argv = [sys.executable, '-B', str(HERE / 'RunRuleReplay.py'), '--source', str(source or parts[name]), '--read', str(folder), '--store', str(store),
                '--knowledge', knowledge, '--result', str(root / (label + '.json')), '--output', str(root / (label + '-overlay')), *level, *extra]
        if not wait:
            return subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        return subprocess.run(argv, capture_output=True, text=True, timeout=300)

    def refused(result, label, message):
        require(result.returncode == 1 and message in result.stderr and not (root / (label + '.json')).exists(), label + ': ' + result.stdout + result.stderr)
        print(label + ': refused', flush=True)

    def variant(label, name, change):
        """Copy the read and alter one document, as a stand-in for a reader that says something else."""
        target = root / (label + '-read')
        shutil.copytree(read, target)
        listing = json.loads((target / 'Documents.json').read_bytes())
        entry = listing['documents'][str(parts[name])]
        path = target / entry['directory'] / 'document.json'
        document = json.loads(path.read_bytes())
        change(document, next(s for s in document['feature_timeline']['$tuple'] if (s.get('definition') or {}).get('$type') == 'ExtrusionFeature'))
        path.write_text(json.dumps(document))
        entry['document'] = sha256(path.read_bytes()).hexdigest()
        (target / 'Documents.json').write_text(json.dumps(listing))
        return target

    for name in ('Baseline', 'HeldDepth', 'Inclined'):
        result = replay(name, name)
        require(result.returncode == 0, name + ': ' + result.stderr)
        report = json.loads(result.stdout)
        require(set(report['fields'].values()) == {'agrees'} and not report['closed'] and report['remaining'], name + ': ' + result.stdout)
        print(f"{name}: applied, both values agree with the reader; 0 gaps closed, {report['remaining']} remain", flush=True)
    again = replay('Baseline', 'Again')
    require(again.returncode == 0 and (root / 'Again-overlay/Overlay.json').read_bytes() == (root / 'Baseline-overlay/Overlay.json').read_bytes(), 'overlay is not reproducible')
    print('same inputs give an identical overlay', flush=True)

    def erase(document, step):
        step['definition']['end_condition'] = None
    result = replay('Baseline', 'Erased', folder=variant('Erased', 'Baseline', erase))
    require(result.returncode == 0 and json.loads(result.stdout)['fields'] == {'end_condition': 'added', 'depth_m': 'agrees'}, 'missing value: ' + result.stdout + result.stderr)
    print('a value the reader lacks is added to the overlay only', flush=True)
    def shift(document, step):
        step['definition']['length']['value'] += .01
    result = replay('Baseline', 'Conflict', folder=variant('Conflict', 'Baseline', shift))
    require(result.returncode == 2 and json.loads(result.stdout)['conflicts'] == ['depth_m'], 'conflict: ' + result.stdout + result.stderr)
    print('a disagreement is reported as contradicted, never overwritten', flush=True)
    def move(document, step):
        for span in step['provenance']['spans']['$tuple']:
            span['offset'] += 10_000_000
    refused(replay('Baseline', 'WrongOwner', folder=variant('WrongOwner', 'Baseline', move)), 'WrongOwner', 'exactly one feature')

    def relabel(document, step):
        document['source']['container_version'] = 999
    refused(replay('Baseline', 'WrongConditions', folder=variant('WrongConditions', 'Baseline', relabel)), 'WrongConditions', 'another container version')
    def split(document, step):
        # Cut the owner's span between its end record and its depth record and give the rest to a second feature.
        rest = json.loads(json.dumps(step))
        rest['id'] += ':other'
        overlay = json.loads((root / 'Baseline-overlay/Overlay.json').read_bytes())
        proofs = {r['field']: r['provenance'] for r in overlay['fields']}
        edge = proofs['depth_m'].get('record_offset', proofs['depth_m'].get('parameter_offset'))
        for mine, other in zip(step['provenance']['spans']['$tuple'], rest['provenance']['spans']['$tuple'], strict=True):
            if mine['offset'] < edge < mine['offset'] + mine['length']:
                end = mine['offset'] + mine['length']
                mine['length'] = edge - mine['offset']
                other['offset'], other['length'] = edge, end - edge
        document['feature_timeline']['$tuple'].append(rest)
    refused(replay('Baseline', 'SplitOwner', folder=variant('SplitOwner', 'Baseline', split)), 'SplitOwner', 'feature')

    refused(replay('Blind', 'NotMidplane'), 'NotMidplane', 'outside source-owned midplane boss scope')
    refused(replay('Baseline', 'BlindLevel', level=()), 'BlindLevel', 'requires explicit acceptance')
    refused(replay('Baseline', 'Write', '--purpose', 'write'), 'Write', 'cannot be returned for writing')
    changed = root / 'Changed.SLDPRT'
    changed.write_bytes(parts['Baseline'].read_bytes() + b' ')
    refused(replay('Baseline', 'ChangedSource', source=changed), 'ChangedSource', 'does not hold this exact source')

    require((root / 'Baseline.json').is_file(), 'missing earlier result')
    shutil.rmtree(root / 'Baseline-overlay')
    process = replay('Baseline', 'Baseline', wait=False)
    deadline = time.monotonic() + 60
    while (root / 'Baseline.json').exists() and time.monotonic() < deadline and process.poll() is None:
        time.sleep(.01)
    process.kill(); process.wait()
    require(not (root / 'Baseline.json').exists() and not (root / 'Baseline-overlay').exists(), 'interrupted rerun kept the earlier success')
    print('an interrupted rerun leaves no earlier success behind', flush=True)

    shutil.copytree(root / 'rules', root / 'withdrawn')
    with sqlite3.connect(root / 'withdrawn/Knowledge/Knowledge.sqlite3') as db:
        db.execute("INSERT INTO pending VALUES ('source-owned-midplane', 'newer-attempt')")
    refused(replay('Baseline', 'Withdrawn', store=root / 'withdrawn/Knowledge'), 'Withdrawn', 'unfinished evaluation')
    shutil.copytree(root / 'rules', root / 'racing')
    # The process stops itself between its last check and its publication, while a new evaluation asks to withdraw the rule.
    marker = root / 'publishing'
    process = replay('Baseline', 'Race', store=root / 'racing/Knowledge', wait=False, env=dict(os.environ, RULE_REPLAY_TEST_BEFORE_PUBLISH=str(marker)))
    deadline = time.monotonic() + 120
    while not marker.exists() and process.poll() is None and time.monotonic() < deadline:
        time.sleep(.02)
    require(marker.exists(), 'replay never reached publication')
    with sqlite3.connect(root / 'racing/Knowledge/Knowledge.sqlite3', timeout=.5) as db:
        try:
            db.execute("INSERT INTO pending VALUES ('source-owned-midplane', 'newer-attempt')")
            db.commit()
        except sqlite3.OperationalError as error:
            require('locked' in str(error), str(error))
            db.rollback()
        else:
            raise ValueError('a rule was withdrawn between its last check and its publication')
    gate = next((root / 'rules/Gate').glob('*/GateHistory.sqlite3'))
    with sqlite3.connect(gate, timeout=.5) as db:
        try:
            db.execute('UPDATE history SET state=state')
            db.commit()
        except sqlite3.OperationalError as error:
            require('locked' in str(error), str(error))
            db.rollback()
        else:
            raise ValueError('a new gate verdict was published between the last check and the publication')
    marker.unlink()
    require(process.wait(60) == 0 and (root / 'Race.json').is_file(), 'replay did not publish after the withdrawal waited')
    print('a withdrawal cannot slip in between the last check and the publication', flush=True)
    (root / 'Baseline-overlay.partial').mkdir(exist_ok=True)
    require(replay('Baseline', 'Baseline').returncode == 0 and replay('Baseline', 'Baseline').returncode == 0, 'leftovers of an earlier run block a rerun')
    print('leftovers and earlier output do not block a rerun', flush=True)
    note = next((root / 'Baseline-overlay/Before').iterdir()) / 'note.txt'
    note.write_text('kept')
    refused(replay('Baseline', 'Baseline'), 'Baseline', 'output folder holds other files')
    require(note.read_text() == 'kept', 'cleanup removed a file the replay did not write')
    print('a foreign file in the output folder is kept and stops the rerun', flush=True)
    print(json.dumps(dict(result='PASS', evidence_level='disclosed_disjoint, not blind', gaps_closed=0, native_acceptance='not_established')))


if __name__ == '__main__':
    main()
