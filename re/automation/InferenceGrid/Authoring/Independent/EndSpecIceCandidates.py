# SPDX-License-Identifier: MIT
"""Compare provisional source-derived grammar overlays with the pinned typed reader."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import fields, is_dataclass, replace
import gzip
import hashlib
import importlib
import json
import re
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
REVISION = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'
STOPS = ROOT / 're/automation/Acceptance/TypedStops'
FORBIDDEN = re.compile(r'holdout|hidden|reserved|p05|v8|revol|jdharcourt', re.I)


def freeze(value, seen):
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        return ['float', value.hex()]
    if isinstance(value, bytes):
        return ['bytes', len(value), hashlib.sha256(value).hexdigest()]
    if isinstance(value, (list, tuple)):
        return [freeze(x, seen) for x in value]
    if isinstance(value, dict):
        return {k: freeze(v, seen) for k, v in sorted(value.items())}
    if isinstance(value, (set, frozenset)):
        return sorted((freeze(x, seen) for x in value), key=repr)
    if is_dataclass(value):
        identity = id(value)
        if identity in seen:
            return ['reference', seen[identity]]
        seen[identity] = len(seen)
        return [type(value).__module__, type(value).__name__, seen[identity],
                {f.name: freeze(getattr(value, f.name), seen) for f in fields(value)}]
    raise TypeError('unsupported graph value: ' + str(type(value)))


def fingerprint(value):
    data = json.dumps(freeze(value, {}), sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(data).hexdigest()


def run_one(job):
    path, expected, reader, trace_expected = job
    sys.path[:0] = [str(Path(reader) / 'src'), str(ROOT / 're/automation'), str(HERE)]
    import TypedStops
    from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField as F
    from InferenceGrid.Authoring.Mirror.Grammar import layouts as mirror_layouts
    ctx = importlib.import_module('convert.adapters.solidworks.Archive.Resolved.MakeResolvedCtx')
    resolved = importlib.import_module('convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut')
    original_read, original_body, original_mbs = resolved.ReadResolvedMut, resolved.ReadBodyMut, resolved.ReadMbsMut
    layouts, schemas, virtuals = ctx.KResolvedLayouts, ctx.KResolvedSchemas, ctx.KResolvedVirtuals
    observed = {}
    trace = []

    def capture(*args, **kwargs):
        result = original_read(*args, **kwargs)
        observed['graph'] = fingerprint(result)
        return result

    def body(context, graph_reader, node):
        result = original_body(context, graph_reader, node)
        name = node.ClassValue.NameValue
        if trace_expected and name in ('moFromEndSpec_c', 'moExtrusion_c', 'moICE_c'):
            end = graph_reader.Cursor.OffsetValue
            item = {'class': name, 'start': node.StartOffset, 'end': end}
            if name == 'moFromEndSpec_c':
                child = node.FieldsValue.get('f28')
                item.update(t=node.FieldsValue['t'], direction=node.FieldsValue.get('f20'),
                            child_start=getattr(child, 'StartOffset', None),
                            child_end=getattr(child, 'EndOffset', None))
            trace.append(item)
        return result

    def mbs(context, graph_reader, node):
        start = graph_reader.Cursor.OffsetValue
        result = original_mbs(context, graph_reader, node)
        if trace_expected:
            trace.append({'class': 'MBS footer', 'start': start, 'end': graph_reader.Cursor.OffsetValue})
        return result

    resolved.ReadResolvedMut = capture
    baseline = TypedStops.worker(path, expected, reader)
    baseline_graph = observed.get('graph')
    observed.clear()
    new_layouts = dict(layouts)
    from_spec = list(new_layouts['moFromEndSpec_c'])
    if from_spec[2].ExpressionValue[-1] != ('literal', 5):
        raise ValueError('unexpected raw type-5 branch')
    from_spec[2] = replace(from_spec[2], BodyValue=(F('Node', 'f28', 'moDisplayDim_c'), F('Scalar', 'f20', 'i32')))
    new_layouts['moFromEndSpec_c'] = tuple(from_spec)
    new_layouts['moICE_c'] = new_layouts['moExtrusion_c']
    new_layouts['moCompSolidBody_c'] = mirror_layouts['moCompSolidBody_c']
    for name in ('moEndFace3IntSurfIdRep_c', 'moFromSktEnt3IntSurfIdRep_c'):
        new_layouts[name] = (F('Base', 'er.FUN_4bba8790'), *(F('Scalar', f, 'i32') for f in ('f38', 'f3c', 'f40')))
    atoms = list(new_layouts['moAtomFeature_c'])
    idx, = [i for i, rule in enumerate(atoms) if 'has_f548' in repr(rule.ExpressionValue)]
    atoms[idx] = replace(atoms[idx], BodyValue=(F('Branch', '', ModeValue='Expression',
        ExpressionValue=('compare', ('Eq',), ('class_of', ('node',)), ('literal', 'moICE_c')),
        BodyValue=(F('Embed', 'f548', 'rf.suObArray'),),
        OtherValue=(F('Fail', 'alternate moAtomFeature_c Branch'),)),))
    new_layouts['moAtomFeature_c'] = tuple(atoms)
    ctx.KResolvedLayouts = new_layouts
    ctx.KResolvedSchemas = {**schemas, **{n: (1,) for n in ('moICE_c', 'moCompSolidBody_c', 'moEndFace3IntSurfIdRep_c', 'moFromSktEnt3IntSurfIdRep_c')}}
    ctx.KResolvedVirtuals = {**virtuals, **{('moICE_c', slot): value for (name, slot), value in virtuals.items() if name == 'moExtrusion_c'}}
    resolved.ReadBodyMut = body
    resolved.ReadMbsMut = mbs
    candidate = TypedStops.worker(path, expected, reader)
    candidate_graph = observed.get('graph')
    return {'source': path, 'sha256': expected, 'baseline': baseline, 'candidate': candidate,
            'graph_equal': baseline_graph == candidate_graph if baseline_graph is not None else None,
            'trace': trace}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--reader', required=True)
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--targets-only', action='store_true')
    p.add_argument('--output', required=True)
    args = p.parse_args()
    if subprocess.check_output(['git', '-C', args.reader, 'rev-parse', 'HEAD'], text=True).strip() != REVISION:
        raise ValueError('reader revision differs')
    if subprocess.check_output(['git', '-C', args.reader, 'status', '--porcelain'], text=True).strip():
        raise ValueError('reader is modified')
    sys.path.insert(0, str(HERE))
    import TypedStops
    reserved = TypedStops.reservations()
    roster = json.load(gzip.open(STOPS / 'Roster.json.gz', 'rt'))
    if roster['reader_revision'] != REVISION:
        raise ValueError('roster reader differs')
    targets = set()
    records = {}
    with gzip.open(STOPS / 'Records.jsonl.gz', 'rt') as stream:
        for line in stream:
            row = json.loads(line)
            records.setdefault(row['source_sha256'], []).append(row)
            if any(x.get('class') in ('moFromEndSpec_c', 'moICE_c') for x in row['result']['streams']):
                targets.add(row['source_sha256'])
    jobs = []
    skipped = 0
    roster_paths = set()
    for sha, row in sorted(roster['sources'].items()):
        if sha in reserved['hashes'] or (args.targets_only and sha not in targets):
            continue
        for path in row['paths']:
            source = (ROOT / path).resolve()
            roster_paths.add(str(source).lower())
            if not source.is_relative_to(ROOT):
                raise ValueError('roster path escapes checkout')
            if FORBIDDEN.search(path) or FORBIDDEN.search(str(source)) or TypedStops.excluded(source, reserved):
                skipped += 1
                continue
            jobs.append((str(source), sha, args.reader, sha in targets))
    # Compare index identities before opening any additional unreserved file.
    index = subprocess.check_output(['git', 'ls-files', '-s', '-z'], cwd=ROOT).decode().split('\0')
    entries = [(line.split('\t', 1)[1], line.split()[1]) for line in index if '\t' in line]
    excluded_oids = {oid for path, oid in entries if FORBIDDEN.search(path) or TypedStops.excluded(ROOT / path, reserved)}
    if not args.targets_only:
        for path, oid in entries:
            source = (ROOT / path).resolve()
            if (not path.lower().endswith('.sldprt') or FORBIDDEN.search(path)
                    or not source.is_relative_to(ROOT) or FORBIDDEN.search(str(source))
                    or TypedStops.excluded(source, reserved) or str(source).lower() in roster_paths):
                continue
            if oid in excluded_oids:
                raise ValueError('additional source shares excluded indexed blob')
            raw = source.read_bytes()
            if hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != oid:
                raise ValueError('additional source differs from indexed blob')
            sha = hashlib.sha256(raw).hexdigest()
            if sha in reserved['hashes']:
                raise ValueError('additional source hash is reserved')
            jobs.append((str(source), sha, args.reader, False))
    with ProcessPoolExecutor(max_workers=args.jobs, max_tasks_per_child=1) as pool:
        results = list(pool.map(run_one, jobs))
    summary = Counter({'excluded_roster_paths': skipped})
    for row in results:
        summary['paths'] += 1
        before, after = row['baseline'], row['candidate']
        recorded = records.get(row['sha256'])
        if recorded is None:
            summary['additional_indexed_paths'] += 1
        elif not any(x['result'] == before for x in recorded):
            raise ValueError('baseline differs from recorded evidence: ' + row['source'])
        for b, a in zip(before['streams'], after['streams'], strict=True):
            if b['stream'] != a['stream']:
                raise ValueError('stream roster changed')
            if b['status'] == 'success':
                summary['previously_successful_streams'] += 1
                if a != b:
                    raise ValueError('successful stream changed: ' + row['source'])
        if row['graph_equal'] is not None:
            summary['successful_graphs_compared'] += 1
            if not row['graph_equal']:
                raise ValueError('successful graph changed: ' + row['source'])
        if row['sha256'] in targets:
            summary['target_paths'] += 1
            summary['targets_completed' if after['status'] == 'complete' else 'targets_held'] += 1
        if before['status'] != after['status']:
            summary['status_transitions'] += 1
    output = {'reader_revision': REVISION, 'summary': dict(summary), 'results': results}
    Path(args.output).write_text(json.dumps(output, sort_keys=True, indent=2) + '\n')
    print(json.dumps(output['summary'], sort_keys=True))
    for row in results:
        if row['sha256'] in targets:
            print(json.dumps({'source': str(Path(row['source']).relative_to(ROOT)), 'sha256': row['sha256'],
                              'candidate': row['candidate']['status'], 'streams': row['candidate']['streams'],
                              'trace': row['trace']}, sort_keys=True))


if __name__ == '__main__':
    main()
