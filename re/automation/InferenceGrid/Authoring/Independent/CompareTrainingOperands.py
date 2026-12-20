# SPDX-License-Identifier: MIT
"""Compare only retained training baselines; report evidence without learning rules."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from RawSketchOperands import RawSketchOperands


# independent source bytes must match the immutable receipt before inspection
def TrainingSamples(root, recipe):
    if re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', recipe) is None:
        raise ValueError('invalid recipe id')
    result = {}
    seen = set()
    for role in ('training_a', 'training_b'):
        receipt_path = root / recipe / (role + '.json')
        receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
        if receipt.get('case', {}).get('recipe') != recipe:
            raise ValueError('receipt recipe mismatch')
        entries = [item for item in receipt['archives'] if re.search(r'-baseline-[ab]\.SLDPRT$', item['file'], re.I)]
        if len(entries) != 2 or len({entry['file'] for entry in entries}) != 2:
            raise ValueError('training role needs two distinct baseline saves')
        result[role] = []
        for entry in sorted(entries, key=lambda value: value['file']):
            if entry.get('save_errors') != 0:
                raise ValueError('baseline save reported errors')
            path = Path(entry['path'])
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest != entry['sha256'] or len(data) != entry['size_bytes']:
                raise ValueError('baseline source differs from receipt')
            if digest in seen:
                raise ValueError('duplicate source across training baselines')
            seen.add(digest)
            result[role].append(dict(file=str(path), sha256=digest, observations=RawSketchOperands(data)))
    return result


# ordinal order is only a comparison aid and does not establish semantic correspondence
def Signature(sample):
    return [dict(owner=row['owner'], dimension_ordinal=row['dimension_ordinal'],
        dimension_name=row['dimension_name'], stream=row['stream'], role=row['role'],
        operands=[dict(kind_code=operand['kind_code'], entity_index=operand['entity_index'])
                  for operand in row['operands']]) for row in sample['observations']]


# absolute and relative offsets are reported independently of scalar values
def Positions(sample):
    return [dict(owner=row['owner'], dimension_ordinal=row['dimension_ordinal'],
        dimension_offset=row['dimension_offset'],
        operand_offsets=[operand['offset'] for operand in row['operands']],
        relative_offsets=[None if row['dimension_offset'] is None else operand['offset'] - row['dimension_offset']
                          for operand in row['operands']]) for row in sample['observations']]


# pairwise comparisons preserve the observed rows rather than infer an entity mapping
def CompareTraining(root, recipe):
    samples = TrainingSamples(root, recipe)
    flat = [(role, sample) for role, values in samples.items() for sample in values]
    comparisons = []
    for index, (left_role, left) in enumerate(flat):
        for right_role, right in flat[index + 1:]:
            comparisons.append(dict(left=left['sha256'], right=right['sha256'],
                relationship='repeat_save' if left_role == right_role else 'different_training_case',
                signature_equal=Signature(left) == Signature(right),
                absolute_positions_equal=Positions(left) == Positions(right)))
    return dict(recipe=recipe, roles=list(samples), promotion='none',
        interpretation='ordinal comparisons only; operand to entity associations remain unresolved',
        samples=samples, positions={sample['sha256']: Positions(sample) for _, sample in flat},
        comparisons=comparisons)


# explicit recipe input prevents a diagnostic run from traversing unrelated captures
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('recipe')
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(CompareTraining(args.root, args.recipe), indent=2, allow_nan=False))


# direct invocation is intended for offline deterministic evidence generation
if __name__ == '__main__':
    main()
