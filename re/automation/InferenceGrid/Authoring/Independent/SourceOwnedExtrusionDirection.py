# SPDX-License-Identifier: MIT
"""Bounded source-owned effective direction for one local blind boss."""
from ExtrusionDirectionOwner import identify_direction
from SketchExternalRef import _graph


def observe(raw):
    _, model, _, _, _ = _graph(raw)
    bosses = [operation for operation in model.operations if operation.kind == 'join']
    if len(bosses) != 1:
        raise ValueError('requires exactly one boss operation')
    result = identify_direction(raw, bosses[0].object_id)
    if result['status'] != 'identified':
        raise ValueError(result['reason'])
    evidence = result['evidence']
    end = next(item for item in evidence['classes'] if item['name'] == 'moEndSpec_c')
    provenance = dict(stream=evidence['stream'], record_class=end['name'],
                      record_offset=end['start'], record_end=end['end'],
                      field=evidence['reverse_field'], offset=evidence['reverse_offset'],
                      length=evidence['reverse_length'], classes=evidence['classes'],
                      profile_id=result['profile_id'], plane_id=evidence['plane_id'],
                      normal_source=evidence['normal_source'])
    return dict(direction=result['effective_direction'], direction_provenance=provenance)
