# SPDX-License-Identifier: MIT
"""Compare a frozen extrusion candidate with its independently reserved captures."""
import json
import math
from hashlib import sha256
from pathlib import Path

from CaseEvidence import CaseEvidence, ControlTokens
from ExtrusionDimensions import Dimensions, Shape
from Records import digest


def Qualify(path, intent_sha256, rows, check_owner):
    """Verify native evidence; check_owner must reject any lost reservation or exposure."""
    return QualifyCases(path, intent_sha256, [CaseEvidence(row) for row in rows], check_owner)


def QualifyCases(path, intent_sha256, cases, check_owner):
    from convert import open_document
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != intent_sha256:
        raise ValueError('frozen intent changed')
    intent = json.loads(raw)
    model = intent['model']
    if (intent['schema'] != 1 or intent['model_sha256'] != digest(model)
            or model['status'] != 'retained_candidate' or model['recipe'] != intent['recipe']
            or not model['fields'] or len(cases) != 2 or len(intent['cases']) != 2
            or not callable(check_owner)):
        raise ValueError('invalid qualification intent')
    used = set(intent['exclusion_tokens'])
    if not used:
        raise ValueError('missing frozen exposure')
    receipts = []
    values = {key: set() for key in model['fields']}
    for reserved, case in zip(intent['cases'], cases, strict=True):
        if case['case'] != reserved['selection']['case']:
            raise ValueError('capture differs from frozen case')
        planned = ControlTokens(case['case'])
        if set(reserved['tokens']) != planned or not planned.issubset(case['tokens']):
            raise ValueError('changed reservation tokens')
        tokens = set(case['tokens'])
        if not used.isdisjoint(tokens):
            raise ValueError('validation evidence overlaps frozen exposure')
        check_owner(intent_sha256, tokens)
        used.update(tokens)
        matches = []
        for sample in case['samples']:
            if sample['build'] != intent['pins']['build']:
                raise ValueError('different native build')
            native, = [f for f in sample['native']['feature_tree'] if f['name'] == 'RecipeFeature']
            if (native['operation']['kind'] != 'extrude' or native['suppressed']
                    or native['error_code'] or native['warning']):
                raise ValueError('invalid native extrusion')
            doc = open_document(sample['raw'], source_format='solidworks.sldprt', strict=True,
                                include_brep=False, include_tessellation=False)
            owner, = [f for f in doc.feature_timeline if f.name == native['name']
                      and f.attributes.get('native_type') == 'Extrusion']
            dims = Dimensions(sample['raw'], owner)
            if Shape(owner.attributes, dims) != model['shape']:
                raise ValueError('extrusion shape mismatch')
            for field, name in model['fields'].items():
                observed = native['operation'][field]
                actual = dims[name]['value']
                if (type(observed) not in (int, float) or not math.isfinite(observed)
                        or actual != observed):
                    raise ValueError('native extrusion dimension mismatch')
                values[field].add(observed)
            matches.append(sample['source'])
        receipts.append(dict(source=case['source'], tokens=sorted(tokens), matches=matches))
    if any(len(v) < 2 for v in values.values()):
        raise ValueError('missing independent field variation')
    for receipt in receipts:
        check_owner(intent_sha256, set(receipt['tokens']))
    if Path(path).read_bytes() != raw:
        raise ValueError('frozen intent changed during qualification')
    return dict(status='qualified_field', intent_sha256=intent_sha256,
                model_sha256=intent['model_sha256'], evidence=receipts,
                publication=False, native_acceptance='not_established')
