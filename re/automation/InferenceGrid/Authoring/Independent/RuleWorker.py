# SPDX-License-Identifier: MIT
"""Evaluate the frozen midplane rule for a matching offline gap attempt."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
from GapProgress import CAPTURE, RULE, gap_identity, job_directory
from Records import digest
from WorkingFiles import CheckedReader, Hash, Run

LIMIT = ('Disclosed disjoint validation, not blind; no new capture, gap repair, '
         'publication or native acceptance is established.')


def require(value, message):
    if not value:
        raise ValueError(message)


def save(path, data):
    with path.open('x', encoding='utf-8') as out:
        json.dump(data, out, indent=2, sort_keys=True, allow_nan=False)
        out.write('\n')


def path_for(value):
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def evidence_for(record, directory, original, source_hash, runner, chain_report, replay):
    pins = {}
    def add(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = Hash(path)
        require(expected is None or actual == expected, 'evidence changed: ' + str(path))
        require(str(path) not in pins or pins[str(path)] == actual, 'conflicting evidence pins')
        pins[str(path)] = actual
    add(original, source_hash)
    add(runner)
    for name in ('RunRuleChain.py', 'RuleGate.py', 'RuleContract.py', 'GapKnowledge.py', 'SourceConditions.py', 'ClassIdentity.py'):
        add(HERE / name)
    add(chain_report)
    add(directory / 'Knowledge.json')
    add(directory / 'Experiment.json')
    add(replay)
    for item in record['implementation']:
        add(path_for(item['path']), item['sha256'])
    for reference in record['evaluations']:
        evaluation = path_for(reference['path'])
        add(evaluation, reference['sha256'])
        data = json.loads(evaluation.read_bytes())
        for dependency in data.get('harness_and_dependencies', []):
            add(path_for(dependency['path']), dependency['sha256'])
        for row in data['rows']:
            for key in ('source', 'measurement'):
                value = row.get(key + '_path')
                pin = row.get(key + '_sha256')
                if value and pin:
                    require(not value.startswith('tar:'), 'archived evidence is not supported by this worker')
                    add(path_for(value), pin)
    return [{'path': path, 'sha256': value} for path, value in sorted(pins.items())]


def execute(args, job, index, selection_path, ranking_path):
    selection_raw, ranking_raw = selection_path.read_bytes(), ranking_path.read_bytes()
    selection, ranking = json.loads(selection_raw), json.loads(ranking_raw)
    ranking_hash = hashlib.sha256(ranking_raw).hexdigest()
    require(selection['schema_version'] == ranking['schema_version'] == 1 and
            selection['capture_authorized'] is False and ranking['capture_authorized'] is False and
            selection['ranking_sha256'] == ranking_hash, 'selection and ranking do not match')
    require(0 <= index < len(selection['decisions']) == len(ranking['ranked']), 'invalid decision index')
    decision, gap = selection['decisions'][index], ranking['ranked'][index]
    require(os.environ.get('GAP_PHASE') == RULE and decision['decision'] in CAPTURE and decision['capture_authorized'] is False,
            'selected action is not the offline rule phase of a capture gap')
    require(all(decision.get(k) == gap.get(k) for k in ('gap', 'stage', 'reason', 'owner', 'files', 'designs', 'blocked'))
            and sorted(decision['sources']) == sorted(gap['sources']), 'decision differs from ranking')
    revision = ranking['reader_revision']
    basis = gap_identity(decision, ranking, selection.get('experiments'), RULE, os.environ.get('GAP_WORKER') or None)
    require(job == 'gap-' + digest(basis), 'job identity does not match selected decision')
    owner = decision.get('owner') or {}
    require(decision.get('recipe') == 'extrude-midplane' and owner.get('kind') == 'extrusion' and
            (owner.get('family_code'), owner.get('operation_code'), owner.get('termination_code')) == (320, 0, 6),
            'no frozen rule is configured for this gap')
    require(revision == args.reader_revision, 'reader revision differs from ranking')
    candidates = [args.source] if args.source else [Path(p) for pin in sorted(decision['usable_sources'])
                                                    for p in ranking['parts'][pin]['paths']]
    source = next((p.resolve() for p in candidates if p.is_file() and not p.is_symlink() and Hash(p) in decision['sources']), None)
    require(source is not None, 'no unchanged original source of the selected gap is available')
    source_hash = Hash(source)
    reader = {'root': str(args.reader_root), 'revision': revision}
    CheckedReader(reader)
    output = job_directory(args.output, job, create=True, fresh=True)
    runner = HERE / 'RunSecondFamilyMidplane.py'
    # One frozen rule keeps one evaluation, so another gap reuses it instead of creating a rival record.
    frozen = args.rule_store / 'Frozen' / hashlib.sha256((Hash(runner) + revision).encode()).hexdigest()[:24]
    if not (frozen / 'Knowledge.json').is_file():
        shutil.rmtree(frozen, ignore_errors=True)
        run = subprocess.run([sys.executable, '-B', str(runner), '--reader', str(args.reader_root), '--output', str(frozen)],
                             cwd=ROOT, capture_output=True, text=True)
        require(run.returncode == 0, 'frozen rule runner held: ' + (run.stderr or run.stdout)[-1200:])
    record = json.loads((frozen / 'Knowledge.json').read_bytes())
    require(record['family'] == 'midplane-extrusion' and record['reader_revision'] == revision, 'wrong frozen rule')
    result = subprocess.run([sys.executable, '-B', str(HERE / 'RunRuleChain.py'), '--record', str(frozen / 'Knowledge.json'),
                             '--evaluations', str(frozen), '--store', str(args.rule_store), '--prepare',
                             '--reader-root', str(args.reader_root), '--evidence-level', 'disclosed_disjoint'],
                            cwd=ROOT, capture_output=True, text=True)
    require(result.returncode in (0, 2, 3), 'rule chain failed: ' + result.stderr[-1200:])
    chain = json.loads(result.stdout)
    chain_path = output / 'RuleChain.json'
    save(chain_path, chain)
    verdict = chain['verdict']
    if result.returncode == 2:
        return 'rejected', 'The independent rule gate contradicted the candidate: ' + '; '.join(verdict.get('reasons', []))[:1200] + '. ' + LIMIT, [{'path': str(chain_path), 'sha256': Hash(chain_path)}]
    if (result.returncode != 0 or verdict['verdict'] != 'validated' or
            verdict['evidence_level'] != 'disclosed_disjoint' or chain['lookup']['status'] != 'validated'):
        detail = '; '.join(verdict.get('reasons', [])) or chain['lookup'].get('reason', 'lookup refused')
        return 'waiting_evidence', 'The independent rule gate or lookup held the candidate: ' + detail[:1200] + '. ' + LIMIT, [{'path': str(chain_path), 'sha256': Hash(chain_path)}]
    replay_dir = output / 'reread'
    replay_dir.mkdir()
    reread = Run([source], replay_dir, reader)
    require(not reread['holds'] and len(reread['documents']) == 1, 'original strict reread held')
    document = reread['documents'][str(source)]
    require(document['strict'] is True and not document['errors'] and document['revision'] == revision,
            'original reread was not strict')
    require(Hash(source) == source_hash and selection_path.read_bytes() == selection_raw and
            ranking_path.read_bytes() == ranking_raw, 'inputs changed during attempt')
    CheckedReader(reader)
    replay = replay_dir / 'Output' / 'Documents.json'
    evidence = evidence_for(record, frozen, source, source_hash, runner, chain_path, replay)
    prepared = args.rule_store / 'Prepared' / (chain['knowledge_sha256'] + '.json')
    require(Hash(prepared) == chain['knowledge_sha256'], 'prepared knowledge changed')
    evidence.append({'path': str(prepared.resolve()), 'sha256': Hash(prepared)})
    # Any later evaluation of this rule changes its gate history, which withdraws results that relied on the old verdict.
    history = args.rule_store / 'Gate' / record['rule_id'] / 'GateHistory.sqlite3'
    evidence.append({'path': str(history.resolve()), 'sha256': Hash(history)})
    for ref in json.loads(prepared.read_bytes())['reader_files']:
        reader_file = args.reader_root / ref['path']
        require(Hash(reader_file) == ref['sha256'], 'prepared reader evidence changed')
        evidence.append({'path': str(reader_file.resolve()), 'sha256': ref['sha256']})
    read_folder = replay_dir / 'Output' / document['directory']
    for path in (read_folder / 'document.json', read_folder / 'receipt.json'):
        evidence.append({'path': str(path.resolve()), 'sha256': Hash(path)})
    if args.replay_argv:
        try:
            config = args.replay_argv.resolve(strict=True)
            raw = config.read_bytes()
            argv = json.loads(raw)
            require(isinstance(argv, list) and argv and all(isinstance(x, str) and x for x in argv)
                    and Path(argv[0]).is_absolute(), 'replay command must be an argv with an absolute executable')
            receipt = output / 'Replay.json'
            env = dict(os.environ, GAP_REPLAY_SOURCE=str(source), GAP_REPLAY_SOURCE_SHA256=source_hash,
                       GAP_REPLAY_KNOWLEDGE_SHA256=chain['knowledge_sha256'],
                       GAP_REPLAY_STORE=str(args.rule_store), GAP_REPLAY_RESULT=str(receipt),
                       GAP_REPLAY_READ=str(replay_dir / 'Output'),
                       GAP_REPLAY_READER_ROOT=str(args.reader_root), GAP_REPLAY_READER_REVISION=revision)
            replay_run = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True)
            require(replay_run.returncode == 0, 'exit ' + str(replay_run.returncode) + ': ' + (replay_run.stderr or replay_run.stdout)[-900:])
            replay_result = json.loads(receipt.read_bytes())
            require(replay_result.get('status') == 'applied' and replay_result.get('source_sha256') == source_hash and
                    replay_result.get('knowledge_sha256') == chain['knowledge_sha256'], 'replay receipt binding differs')
            references = replay_result.get('evidence')
            require(isinstance(references, list) and references, 'replay requires pinned evidence')
            for ref in references:
                require(isinstance(ref, dict) and set(ref) == {'path', 'sha256'} and
                        Path(ref['path']).is_absolute() and Hash(Path(ref['path'])) == ref['sha256'],
                        'replay evidence missing or changed')
            require(config.read_bytes() == raw and Hash(source) == source_hash, 'replay inputs changed')
            CheckedReader(reader)
            evidence.extend(references)
            evidence.extend({'path': str(Path(a).resolve()), 'sha256': Hash(Path(a))} for a in argv[1:] if Path(a).is_absolute() and Path(a).is_file())
            evidence.extend([{'path': str(config), 'sha256': hashlib.sha256(raw).hexdigest()},
                             {'path': str(receipt), 'sha256': Hash(receipt)}])
            return ('completed', 'Rule validated at disclosed_disjoint level; configured replay reported application '
                    'to the bound original and closed ' + str(len(replay_result.get('closed', []))) + ' gaps. ' + LIMIT, evidence)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            return ('waiting_evidence', 'Rule validated at disclosed_disjoint level; configured replay held: '
                    + (str(exc)[:1200] or type(exc).__name__) + '. ' + LIMIT, evidence)
    return ('waiting_evidence', 'Frozen rule validated at disclosed_disjoint level and original was strictly reread; '
            'the rule was not applied to that read. A bound rule replay and gap repair evidence remain required. ' + LIMIT,
            evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--source', type=Path, help='original part; default is the first usable source of the gap')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--rule-store', type=Path, required=True)
    parser.add_argument('--replay-argv', type=Path, help='JSON argv for a trusted rule replay command')
    args = parser.parse_args()
    require((args.replay_argv is None or args.replay_argv.is_absolute()) and
            (args.source is None or args.source.is_absolute()) and
            all(path.is_absolute() for path in (args.reader_root, args.output, args.rule_store)),
            'all configured paths must be absolute')
    job = os.environ['GAP_JOB']
    require(re.fullmatch(r'gap-[0-9a-f]{64}', job) is not None, 'invalid job identity')
    result_path = Path(os.environ['GAP_RESULT'])
    require(result_path.is_absolute(), 'result path must be absolute')
    try:
        outcome, reason, evidence = execute(args, job, int(os.environ['GAP_INDEX']),
                                            Path(os.environ['GAP_SELECTION']), Path(os.environ['GAP_RANKING']))
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError,
            ImportError, subprocess.SubprocessError) as exc:
        outcome, reason, evidence = 'waiting_evidence', 'Rule work held: ' + (str(exc)[:1500] or type(exc).__name__) + '. ' + LIMIT, []
    save(result_path, {'job': job, 'outcome': outcome, 'reason': reason, 'evidence': evidence})
    print(json.dumps({'job': job, 'outcome': outcome, 'reason': reason}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
