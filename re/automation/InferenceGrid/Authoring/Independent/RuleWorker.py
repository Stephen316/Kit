# SPDX-License-Identifier: MIT
"""Evaluate a frozen read rule for a matching offline gap attempt."""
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
from GapIntake import dependencies
from GapProgress import CAPTURE, OFFLINE, RULE, gap_identity, job_directory
from Records import digest
from WorkingFiles import CheckedReader, Hash, Run

SOURCES = 5
LIMIT = ('Disclosed disjoint validation, not blind; no new capture, gap repair, '
         'publication or native acceptance is established.')
RULES = (
    {'selector': 'extrude-midplane', 'runner': 'RunSecondFamilyMidplane.py', 'family': 'midplane-extrusion',
     'test': lambda d: d.get('decision') in CAPTURE and d.get('recipe') == 'extrude-midplane'
             and (d.get('owner') or {}).get('kind') == 'extrusion'
             and tuple((d.get('owner') or {}).get(k) for k in ('family_code', 'operation_code', 'termination_code')) == (320, 0, 6)},
    {'selector': 'stage:missing_extrusion_direction', 'runner': 'RunPrincipalBossDirection.py', 'family': 'extrusion-direction',
     'test': lambda d: d.get('decision') in OFFLINE | CAPTURE and d.get('stage') == 'missing_extrusion_direction'
             and (d.get('owner') or {}).get('kind') == 'extrusion' and bool(d.get('usable_sources'))
             and tuple((d.get('owner') or {}).get(k) for k in ('family_code', 'operation_code', 'termination_code')) == (320, 0, 0)},
)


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


def evidence_for(record, directory, runner, chain_report):
    pins = {}
    def add(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = Hash(path)
        require(expected is None or actual == expected, 'evidence changed: ' + str(path))
        require(str(path) not in pins or pins[str(path)] == actual, 'conflicting evidence pins')
        pins[str(path)] = actual
    add(runner)
    for name in ('RunRuleChain.py', 'RuleGate.py', 'RuleContract.py', 'GapKnowledge.py', 'SourceConditions.py', 'ClassIdentity.py'):
        add(HERE / name)
    add(chain_report)
    add(directory / 'Knowledge.json')
    add(directory / 'Experiment.json')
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
                    if value.startswith('tar:'):
                        # The rule chain checked the member; pinning its archive keeps that check valid.
                        add(path_for(value[4:].split('!', 1)[0]))
                    else:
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
    require(os.environ.get('GAP_PHASE') == RULE and decision['capture_authorized'] is False,
            'selected action is not an offline rule phase')
    require(all(decision.get(k) == gap.get(k) for k in ('gap', 'stage', 'reason', 'owner', 'files', 'designs', 'blocked'))
            and sorted(decision['sources']) == sorted(gap['sources'])
            and decision.get('usable_sources') == gap.get('usable_sources')
            and set(decision['usable_sources']) <= set(decision['sources']), 'decision differs from ranking')
    revision = ranking['reader_revision']
    selector = os.environ.get('GAP_RULE_KEY') or None
    basis = gap_identity(decision, ranking, selection.get('experiments'), RULE, os.environ.get('GAP_WORKER') or None, selector, os.environ.get('GAP_RERUN') or None)
    require(job == 'gap-' + digest(basis), 'job identity does not match selected decision')
    matches = [rule for rule in RULES if rule['test'](decision) and (selector is None or selector == rule['selector'])]
    require(len(matches) == 1, 'no unique frozen rule is configured for this gap')
    chosen, = matches
    require(revision == args.reader_revision, 'reader revision differs from ranking')
    candidates = [args.source] if args.source else [Path(p) for pin in sorted(decision['usable_sources'])
                                                    for p in ranking['parts'][pin]['paths']]
    originals = {}
    for p in candidates:
        if len(originals) < SOURCES and p.is_file() and not p.is_symlink() and (pin := Hash(p)) in decision['usable_sources'] and pin not in originals:
            originals[pin] = p.resolve()
    require(originals, 'no unchanged original source of the selected gap is available')
    reader = {'root': str(args.reader_root), 'revision': revision}
    CheckedReader(reader)
    output = job_directory(args.output, job, create=True, fresh=True)
    runner = HERE / chosen['runner']
    # One frozen rule keeps one evaluation, so another gap reuses it instead of creating a rival record. Changed rule code is evaluated anew.
    frozen = args.rule_store / 'Frozen' / hashlib.sha256((dependencies([str(runner)]) + revision).encode()).hexdigest()[:24]
    if not (frozen / 'Knowledge.json').is_file():
        shutil.rmtree(frozen, ignore_errors=True)
        run = subprocess.run([sys.executable, '-B', str(runner), '--reader', str(args.reader_root), '--output', str(frozen)],
                             cwd=ROOT, capture_output=True, text=True)
        require(run.returncode == 0, 'frozen rule runner held: ' + (run.stderr or run.stdout)[-1200:])
    record = json.loads((frozen / 'Knowledge.json').read_bytes())
    require(record['family'] == chosen['family'] and record['reader_revision'] == revision, 'wrong frozen rule')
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
    evidence = common_evidence(args, record, frozen, runner, chain, chain_path)
    # A rule may refuse one original for a reason another does not share, so the next one is tried before the gap is held.
    refused = []
    for source_hash, source in originals.items():
        try:
            closed, found = attempt(args, output / source_hash[:16], source, source_hash, record, chain, decision['gap'], reader)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            refused.append(source_hash[:16] + ': ' + (str(exc)[:300] or type(exc).__name__))
            continue
        require(selection_path.read_bytes() == selection_raw and ranking_path.read_bytes() == ranking_raw, 'inputs changed during attempt')
        CheckedReader(reader)
        return ('completed', f'Rule validated at disclosed_disjoint level; replay on original {source_hash[:16]} closed the selected gap there '
                f'({closed} in total). The gap has {len(decision["sources"])} sources; the others were not replayed. ' + LIMIT, evidence + found)
    return ('waiting_evidence', f'Rule validated at disclosed_disjoint level; no replay closed the selected gap on {len(refused)} of '
            f'{len(decision["usable_sources"])} usable originals: ' + '; '.join(refused)[:1400] + '. ' + LIMIT, evidence)


def common_evidence(args, record, frozen, runner, chain, chain_path):
    evidence = evidence_for(record, frozen, runner, chain_path)
    prepared = args.rule_store / 'Prepared' / (chain['knowledge_sha256'] + '.json')
    require(Hash(prepared) == chain['knowledge_sha256'], 'prepared knowledge changed')
    evidence.append(pinned(prepared))
    # Any later evaluation of this rule changes its gate history, which withdraws results that relied on the old verdict.
    evidence.append(pinned(args.rule_store / 'Gate' / record['rule_id'] / 'GateHistory.sqlite3'))
    for ref in json.loads(prepared.read_bytes())['reader_files']:
        reader_file = args.reader_root / ref['path']
        require(Hash(reader_file) == ref['sha256'], 'prepared reader evidence changed')
        evidence.append(pinned(reader_file))
    return evidence


def pinned(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': Hash(path)}


def attempt(args, folder, source, source_hash, record, chain, gap, reader):
    """Reread one original strictly and let the configured command apply the rule to that read."""
    require(args.replay_argv is not None, 'no replay command is configured, so the rule was not applied')
    folder.mkdir()
    reread = Run([source], folder, reader)
    require(not reread['holds'] and len(reread['documents']) == 1, 'original strict reread held')
    document = reread['documents'][str(source)]
    require(document['strict'] is True and not document['errors'] and document['revision'] == args.reader_revision, 'original reread was not strict')
    config = args.replay_argv.resolve(strict=True)
    raw = config.read_bytes()
    argv = json.loads(raw)
    require(isinstance(argv, list) and argv and all(isinstance(x, str) and x for x in argv) and Path(argv[0]).is_absolute(),
            'replay command must be an argv with an absolute executable')
    receipt = folder / 'Replay.json'
    env = dict(os.environ, GAP_REPLAY_SOURCE=str(source), GAP_REPLAY_SOURCE_SHA256=source_hash,
               GAP_REPLAY_KNOWLEDGE_SHA256=chain['knowledge_sha256'], GAP_REPLAY_STORE=str(args.rule_store), GAP_REPLAY_RESULT=str(receipt),
               GAP_REPLAY_READ=str(folder / 'Output'), GAP_REPLAY_READER_ROOT=str(args.reader_root), GAP_REPLAY_READER_REVISION=args.reader_revision)
    run = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    require(run.returncode == 0, 'exit ' + str(run.returncode) + ': ' + (run.stderr or run.stdout)[-900:])
    result = json.loads(receipt.read_bytes())
    require(result.get('status') == 'applied' and result.get('source_sha256') == source_hash and
            result.get('knowledge_sha256') == chain['knowledge_sha256'] and result.get('rule_id') == record['rule_id'], 'replay receipt binding differs')
    references = result.get('evidence')
    require(isinstance(references, list) and references, 'replay requires pinned evidence')
    for ref in references:
        require(isinstance(ref, dict) and set(ref) == {'path', 'sha256'} and Path(ref['path']).is_absolute() and
                Hash(Path(ref['path'])) == ref['sha256'], 'replay evidence missing or changed')
    closed = result.get('closed')
    require(isinstance(closed, list) and gap in closed, f'the rule applied but the selected gap stays open; it closed {len(closed or [])} gaps')
    require(config.read_bytes() == raw and Hash(source) == source_hash, 'replay inputs changed')
    read_folder = folder / 'Output' / document['directory']
    paths = [source, folder / 'Output' / 'Documents.json', read_folder / 'document.json', read_folder / 'receipt.json', config, receipt,
             *(Path(a) for a in argv[1:] if Path(a).is_absolute() and Path(a).is_file())]
    return len(closed), references + [pinned(path) for path in paths]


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
