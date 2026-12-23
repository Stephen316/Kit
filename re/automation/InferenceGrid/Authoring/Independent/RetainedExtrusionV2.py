# SPDX-License-Identifier: MIT
"""Source-bound external-point filtering for the retained extrusion candidate."""
import copy
import hashlib

import RetainedExtrusion as v1
from SketchExternalRef import identify_external_reference

_predict = v1.predict


def predict(raw, doc, hypothesis, baseline):
    v1.require(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == doc['source']['sha256'], 'source bytes do not bind neutral document')
    clean = copy.deepcopy(doc)
    for sketch in clean['sketches']['$tuple']:
        entities = sketch['entities']['$tuple']
        kept = []
        for entity in entities:
            if entity['construction'] or entity['geometry']['$type'] in ('LineGeometry', 'PointGeometry'):
                kept.append(entity)
                continue
            try:
                sketch_id = int(sketch['provenance']['native_id'])
                spans = entity['provenance']['spans']['$tuple']
                identified = [identify_external_reference(raw, sketch_id, span) for span in spans]
            except (KeyError, TypeError, ValueError):
                kept.append(entity)
                continue
            if sum(x['status'] == 'identified' and x['target_kind'] == 'point' for x in identified) != 1:
                kept.append(entity)
        sketch['entities']['$tuple'] = kept
    return _predict(clean, hypothesis, baseline)
