# SPDX-License-Identifier: MIT
"""Exercise typed direction against consumed native measurements and damaged copies."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from convert.adapters.solidworks.Core.Adapter import NativePartModel
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Core.TypedResolved.SavedBody.ReadSavedBlindBody import ReadSavedAtom
from ExtrusionDirectionOwner import identify_direction
from IndependentExtrusion import artifact, document, load_manifest, measures, read_index
from RetainedExtrusion import SameValues


def digest(value):
    return hashlib.sha256(value).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evaluation', type=Path, required=True)
    parser.add_argument('--indices', type=int, nargs='+', required=True)
    parser.add_argument('--reads', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.evaluation.read_bytes())
    check(report['role'] == 'regression', 'only consumed regression evaluations are permitted')
    root, _, artifacts = load_manifest(report['lineage'])
    index = read_index(args.reads)
    for i in args.indices:
        row = report['rows'][i]
        path = Path(row['source_path']).resolve()
        forbidden = ('single turbo dual overhead cam v8', 'hiddencanaries', '/p05/', 'p05-', 'revolve')
        check(not any(s in str(path).lower() for s in forbidden), 'reserved source')
        raw = path.read_bytes()
        check(digest(raw) == row['source_sha256'], 'source changed')
        gt_path = Path(row['measurement_path']).resolve()
        check(not any(s in str(gt_path).lower() for s in forbidden), 'reserved measurement')
        check(path.is_relative_to(root) and gt_path.is_relative_to(root), 'source outside pinned campaign')
        check(artifact(root, artifacts, str(path.relative_to(root))) == raw, 'source artifact changed')
        gt_raw = artifact(root, artifacts, str(gt_path.relative_to(root)))
        check(digest(gt_raw) == row['measurement_sha256'], 'measurement changed')
        gt = json.loads(gt_raw)
        check(gt['status'] == 'completed' and gt['application'] == 'solidworks', 'invalid native measurement')
        obs = [x for x in gt['cases'] if x['case'] == path.stem and x['sha256'] == row['source_sha256']]
        check(len(obs) == 1 and SameValues(measures(obs[0]), row['measured']), 'measurement owner mismatch')
        controls = {x['case']: x for x in gt['cases']}
        check(set(controls) == {'control-before', 'control-after', 'variation'}
              and SameValues(measures(controls['control-before']), measures(controls['control-after']))
              and SameValues(controls['control-before']['parameters_mm'], controls['control-after']['parameters_mm']),
              'native controls do not bracket the measurement')
        doc, _, _ = document(row['source_sha256'], index)
        steps = [s for s in doc['feature_timeline']['$tuple'] if not s['suppressed']
                 and (s.get('definition') or {}).get('$type') == 'ExtrusionFeature']
        check(len(steps) == 1, 'expected one active extrusion')
        feature = steps[0]
        owner_id = feature['attributes']['native_object_id']
        result = identify_direction(raw, owner_id)
        check(result['status'] == 'identified', 'direction held: ' + str(result.get('reason')))
        measured = row['measured']['center_of_mass_mm']
        displacement = sum((measured[j] - result['origin_mm'][j]) * result['effective_direction'][j] for j in range(3))
        check(displacement > 0, 'native centroid contradicts typed effective direction')
        archive = SldprtArchive.from_bytes(raw)
        model = NativePartModel(archive, None)
        check(len(model.operations) == 1 and model.operations[0].object_id == owner_id, 'other native operations present')
        link = ReadNativeLink(archive, 0, ReadSource=True)
        node = IndexFeatures(link)[owner_id]
        atom = ReadSavedAtom(link, node)
        check(atom.FieldsValue['f12c'] == atom.FieldsValue['f130'] == owner_id, 'body producer differs')
        data = archive.require(result['evidence']['stream'])
        def changed(offset, fmt, value):
            damaged = bytearray(data)
            struct.pack_into(fmt, damaged, offset, value)
            streams = dict(archive.streams)
            streams[result['evidence']['stream']] = bytes(damaged)
            return BuildSldprt(streams, Template=raw)
        flipped = identify_direction(changed(result['evidence']['reverse_offset'], '<i', int(not result['reversed'])), owner_id)
        check(flipped['status'] == 'identified' and flipped['reversed'] != result['reversed']
              and all(a == -b for a, b in zip(flipped['effective_direction'], result['effective_direction'])),
              'flipped reverse did not reverse identified direction')
        flipped_projection = sum((measured[j] - result['origin_mm'][j]) * flipped['effective_direction'][j] for j in range(3))
        check(flipped_projection < 0, 'flipped direction did not oppose native centroid')
        wrong = identify_direction(raw, result['profile_id'])
        check(wrong['status'] == 'held', 'wrong owner was accepted')
        ref = next(c for c in result['evidence']['classes'] if c['name'] == 'moCompRefPlane_c')
        check(ref['tag_kind'] == 'classref', 'no class-reference negative control')
        bad_class = identify_direction(changed(ref['tag_offset'], '<H', 0xfffe), owner_id)
        check(bad_class['status'] == 'held', 'corrupt class reference was accepted')
        print(json.dumps(dict(source=str(path), source_sha256=row['source_sha256'], owner=owner_id,
              neutral_direction=feature['definition']['direction'], neutral_operation=feature['operation']['value'],
              direction=result['effective_direction'], reverse=result['reversed'], native_centroid=measured,
              centroid_projection_mm=displacement, typed_body_producer=atom.FieldsValue['f12c'],
              flipped_projection_mm=flipped_projection, wrong_owner='held', corrupt_class='held'), sort_keys=True))


if __name__ == '__main__':
    main()
