# SPDX-License-Identifier: MIT
"""Run one selected retained-control comparison without a CAD process."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
from Records import digest
from GapProgress import gap_identity, job_directory
from WorkingFiles import CheckedReader, Hash, Run
import RetainedExtrusion

LIMIT = 'These are disclosed controls, not blind validation, publication or native acceptance.'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def save(path, data):
    with path.open('x', encoding='utf-8') as out:
        json.dump(data, out, indent=2, sort_keys=True, allow_nan=False)
        out.write('\n')


def snapshot(folder, recipe, retained, revision):
    relative = Path(retained['folder'])
    require(not relative.is_absolute() and '..' not in relative.parts and relative.parts[:4] ==
            ('re', 'automation', 'PairedCaptures', recipe), 'unsafe retained folder')
    target = (folder / relative).resolve(strict=True)
    require(target.is_relative_to(folder.resolve(strict=True)), 'retained folder escapes controls root')
    receipt_path = target / 'receipt.json'
    raw = receipt_path.read_bytes()
    require(re.fullmatch(r'[0-9a-f]{40}', revision) is not None, 'invalid selection source revision')
    committed = subprocess.check_output(['git', '-C', str(ROOT), 'show', revision + ':' + (relative / 'receipt.json').as_posix()], stderr=subprocess.PIPE)
    require(raw == committed, 'capture receipt differs from selection source revision')
    receipt = json.loads(raw)
    require(receipt['recipe_id'] == recipe and receipt['measurements'] == 'measurements.json' and not receipt['errors'], 'invalid capture receipt')
    measurement = target / 'measurements.json'
    require(Hash(measurement) == receipt['measurement_receipt_sha256'], 'capture measurements changed')
    roles = retained['roles']
    require(isinstance(roles, dict) and roles, 'missing selected control hashes')
    files = {}
    for row in receipt['native_files']:
        name = row['file']
        prefix = recipe + '-solidworks-'
        require(isinstance(name, str) and Path(name).name == name and name.startswith(prefix) and name.endswith('.SLDPRT'), 'invalid control name')
        role = name[len(prefix):-len('.SLDPRT')]
        require(role not in files and role in roles and roles[role] == row['sha256'], 'selected roles differ from receipt')
        path = target / name
        require(not path.is_symlink() and path.is_file() and path.stat().st_size == row['size_bytes'] and Hash(path) == roles[role], 'selected control changed or missing: ' + role)
        require(not row['save_errors'] and not row['save_warnings'], 'control save was unhealthy: ' + role)
        files[role] = path
    require(set(files) == set(roles) and len(set(roles.values())) == len(roles), 'missing or duplicate selected roles')
    require({p.name for p in target.glob('*.SLDPRT')} == {p.name for p in files.values()}, 'missing or extra control archives')
    return target, files, hashlib.sha256(raw).hexdigest(), hashlib.sha256(measurement.read_bytes()).hexdigest()


def execute(args, job, index, selection_path, ranking_path):
    selection_raw, ranking_raw = selection_path.read_bytes(), ranking_path.read_bytes()
    selection, ranking = json.loads(selection_raw), json.loads(ranking_raw)
    selection_hash, ranking_hash = hashlib.sha256(selection_raw).hexdigest(), hashlib.sha256(ranking_raw).hexdigest()
    require(selection['schema_version'] == ranking['schema_version'] == 1 and selection['capture_authorized'] is False and ranking['capture_authorized'] is False and selection['ranking_sha256'] == ranking_hash, 'selection and ranking do not match')
    require(index >= 0 and len(selection['decisions']) == len(ranking['ranked']) and index < len(selection['decisions']), 'invalid decision index')
    decision, gap = selection['decisions'][index], ranking['ranked'][index]
    require(decision['decision'] == 'retained_controls' and decision['capture_authorized'] is False, 'not a retained-controls decision')
    require(all(decision.get(k) == gap.get(k) for k in ('gap', 'stage', 'reason', 'owner', 'files', 'designs', 'blocked')) and sorted(decision['sources']) == sorted(gap['sources']), 'decision differs from ranking')
    revision = ranking['reader_revision']
    require(revision == args.reader_revision, 'reader revision differs from ranking')
    basis = gap_identity(decision, ranking, selection.get('experiments'), worker=os.environ.get('GAP_WORKER') or None,
                         rerun=os.environ.get('GAP_RERUN') or None)
    require(job == 'gap-' + digest(basis), 'job identity does not match selected decision')
    recipe = decision['recipe']
    experiment = selection['experiments'][recipe]
    require(experiment['status'] == 'retained_controls', 'experiment is not retained controls')
    if recipe not in ('P03', 'P04'):
        return 'waiting_evidence', f'{recipe}: no retained extrusion comparator supports this recipe. {LIMIT}', []
    retained = experiment['retained']
    folder, files, receipt_pin, measurement_pin = snapshot(args.controls_root, recipe, retained, selection['source_revision'])
    reader = {'root': str(args.reader_root), 'revision': args.reader_revision}
    CheckedReader(reader)
    output = job_directory(args.output, job, create=True, fresh=True)
    report = Run(list(files.values()), output, reader)
    docs = report['documents']
    require(len(docs) == len(files) and set(docs) == {str(p) for p in files.values()}, 'reader did not produce every selected control')
    require(all(d['strict'] is True and not d['errors'] and d['revision'] == revision for d in docs.values()), 'strict neutral read failed')
    comparison = RetainedExtrusion.run(folder, receipt_pin, output / 'Output', revision)
    require(comparison['recipe'] == recipe and comparison['capture_receipt_sha256'] == receipt_pin and comparison['measurement_sha256'] == measurement_pin, 'comparison provenance differs')
    require(snapshot(args.controls_root, recipe, retained, selection['source_revision'])[2:] == (receipt_pin, measurement_pin), 'retained inputs changed during run')
    CheckedReader(reader)
    require(selection_path.read_bytes() == selection_raw and ranking_path.read_bytes() == ranking_raw, 'selection or ranking changed during run')
    status = comparison['status']
    require(status in ('supported', 'ambiguous', 'contradicted'), 'unexpected comparator status')
    evidence = output / 'RetainedExtrusion.json'
    save(evidence, comparison)
    result = {'supported': 'completed', 'ambiguous': 'waiting_evidence', 'contradicted': 'rejected'}[status]
    reason = (f'{recipe}: strictly read and compared {len(files)} retained archives against their captured world curves, '
              f'support names when present, operation, direction, termination, blind depth, volume and centre of mass; comparator status {status}. {LIMIT}')
    by_name = {row['control']: row for row in comparison['controls']}
    bound = [(evidence, Hash(evidence)), (folder / 'receipt.json', receipt_pin),
             (folder / 'measurements.json', measurement_pin),
             (ROOT / 're/solidworks/examples/.SLDPRT/example.SLDPRT', comparison['stock_control_sha256'])]
    for role, source in files.items():
        row = by_name[source.name]
        read_dir = output / 'Output' / docs[str(source)]['directory']
        bound.extend(((source, retained['roles'][role]), (read_dir / 'document.json', row['neutral_sha256']),
                      (read_dir / 'receipt.json', row['reader_receipt_sha256'])))
    require(all(Hash(path) == pin for path, pin in bound), 'comparison evidence changed before settlement')
    return result, reason, [{'path': str(path), 'sha256': pin} for path, pin in bound]


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--controls-root', type=Path, default=ROOT)
    args = parser.parse_args()
    require(all(p.is_absolute() for p in (args.reader_root, args.output, args.controls_root)), 'reader, controls and output paths must be absolute')
    job = os.environ['GAP_JOB']
    require(re.fullmatch(r'gap-[0-9a-f]{64}', job) is not None, 'invalid job identity')
    result_path = Path(os.environ['GAP_RESULT'])
    require(result_path.is_absolute(), 'result path must be absolute')
    try:
        outcome, reason, evidence = execute(args, job, int(os.environ['GAP_INDEX']), Path(os.environ['GAP_SELECTION']), Path(os.environ['GAP_RANKING']))
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError, ImportError, subprocess.SubprocessError) as exc:
        outcome, reason, evidence = 'waiting_evidence', f'Retained comparison for decision index {os.environ.get("GAP_INDEX", "unknown")} held before a supported result: {str(exc)[:1500] or type(exc).__name__}. {LIMIT}', []
    save(result_path, {'job': job, 'outcome': outcome, 'reason': reason, 'evidence': evidence})
    print(json.dumps({'job': job, 'outcome': outcome, 'reason': reason}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
