import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def Digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                             allow_nan=False).encode()).hexdigest()


def Main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('replay', type=Path)
    parser.add_argument('--depth', type=Path, required=True)
    parser.add_argument('--offset', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    depth_raw, offset_raw = args.depth.read_bytes(), args.offset.read_bytes()
    depth, offset = json.loads(depth_raw), json.loads(offset_raw)
    assert sha256(depth_raw).hexdigest() == '79ac1af2ae64a2dd1e8cd2d59be770a92399481c8cd7b0d3b222bc307ac73c19'
    assert sha256(offset_raw).hexdigest() == '93d4019a536fbb7e1ce54b36de740829ebc621292023db9b43ca182ec1ecf647'
    prior = {tuple(c['source']): c for c in depth['cases']}
    discovery = {tuple(c['source']) for report in (depth, offset) for c in report['cases']
                 if c['phase'] == 'discovery'}
    progress_raw = (args.replay/'Progress.json').read_bytes()
    progress = json.loads(progress_raw)
    assert progress['status'] == 'drained' and progress['scope'] == 'typed-offset-only'
    assert not progress['missing']
    receipts, seen, archive_sources, checkpoints = {}, set(), set(), set()
    phases = Counter()
    positions = set()
    for path in args.replay.glob('*.json'):
        if path.name == 'Progress.json':
            continue
        raw = path.read_bytes()
        record = json.loads(raw)
        receipts[path.name] = sha256(raw).hexdigest()
        assert record['key'] == 'typed/extrude-offset-start' and record['status'] == 'compared'
        assert record['rule'] == progress['typed_offset']['rule']
        identity = {k: record[k] for k in ('key', 'source', 'rule')}
        assert path.stem == Digest(identity)
        key = tuple(record['source'])
        assert key in prior and key not in seen
        seen.add(key)
        expected = {s['source']: s for s in prior[key]['samples']}
        assert {s['source'] for s in record['results']} == set(expected)
        for sample in record['results']:
            source = sample['source']
            assert source not in archive_sources
            archive_sources.add(source)
            native = expected[source]
            assert sample['checkpoint'] == native['checkpoint']
            checkpoints.add(sample['checkpoint'])
            fields = sample['fields']
            assert len(fields) == 3
            for name in ('depth1_m', 'offset_m', 'offset_reverse'):
                assert fields[name+'@RecipeFeature']['value'] == native['expected'][name]
            owner = fields['offset_reverse@RecipeFeature']['owner']
            assert owner['owner'] == 'moFromEndSpec_c' and owner['member'] == 'f20'
            assert owner['offset'] == fields['offset_reverse@RecipeFeature']['offset']
            positions.add(owner['offset'])
            phases['discovery' if key in discovery else 'independent'] += 1
    assert seen == set(prior) and len(seen) == len(checkpoints) == 58
    assert len(archive_sources) == 580 and Digest(receipts) == progress['receipts']
    assert progress['counts'] == {'compared': 58, 'projections': 580, 'fields': 1740}
    evidence = dict(task='A08b-AutoResolve-TypedRegistry', revision=progress['revision'],
                    reader=progress['reader'], typed_offset={k: v for k, v in progress['typed_offset'].items() if k != 'path'},
                    registry=progress['registry'], sources=progress['sources'],
                    counts=progress['counts'], cases=58, files=580, checkpoints=58,
                    phases=dict(phases), discovery_cases=len(discovery),
                    absolute_positions=sorted(positions), receipts=progress['receipts'],
                    progress_sha256=sha256(progress_raw).hexdigest(),
                    depth_report_sha256=sha256(depth_raw).hexdigest(),
                    offset_report_sha256=sha256(offset_raw).hexdigest(),
                    native_calls=0, native_acceptance='not_established',
                    scope=progress['scope'])
    evidence['unsupported_registry_recipes'] = progress['unsupported']
    args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(json.dumps(evidence))


if __name__ == '__main__':
    Main()
