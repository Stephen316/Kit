# SPDX-License-Identifier: MIT
"""Effective direction of the only blind boss of a part, read from its own typed records on any principal plane."""
from math import isfinite
from struct import calcsize

from BossDirectionState import ReadDirections
from SketchExternalRef import STREAM, _class_evidence, _graph


def require(value, message):
    if not value:
        raise ValueError(message)


def observe(raw):
    from convert.adapters.solidworks.Container.Archive import ReadTag
    from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
    from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
    from convert.adapters.solidworks.Core.TypedResolved.ReadParents import ReadParents
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative

    data, model, link, _, definitions = _graph(raw)
    bosses = [o for o in model.operations if o.kind == 'join']
    require(len(bosses) == 1, 'requires exactly one boss operation')
    operation, = bosses
    features = [f for f in model.features if f.object_id == operation.object_id]
    require(len(features) == 1, 'missing or ambiguous native owner')
    feature, = features
    require(model.active_configuration_id == 0 and feature.class_name == 'moExtrusion_c'
            and (operation.family_code, operation.operation_code) == (320, 0) and operation.schema_code in (64, 192)
            and feature.native_stream == operation.native_stream == STREAM, 'outside ordinary local boss scope')
    nodes = IndexFeatures(link)
    node = RequireNative(nodes[operation.object_id], 'moExtrusion_c')
    owner = ReadExtrude(link, node, nodes)
    profile, end = owner.ProfileValue, owner.EndValue
    require(node.ClassValue.SchemaValue == profile.ClassValue.SchemaValue == end.ClassValue.SchemaValue == 1
            and ReadParents(node) == (profile,) and NativeNodeId(profile) == operation.profile_id
            and operation.dependencies == (operation.profile_id,) and ReadNativeName(node) == feature.name
            and profile.EndOffset <= node.StartOffset, 'owner or parent mismatch')
    # The model gives the record either exactly, or from behind its own tag to behind the next record's tag.
    # After the last record of the stream there is no tag, only the four byte count of an empty list.
    body = node.StartOffset + ReadTag(data, node.StartOffset).size
    following = node.EndOffset + (ReadTag(data, node.EndOffset).size if feature.native_end > node.EndOffset else 0)
    if feature.native_end == node.EndOffset + 4 and data[node.EndOffset:feature.native_end] == bytes(4):
        following = feature.native_end
    require((feature.native_offset, feature.native_end) in ((node.StartOffset, node.EndOffset), (body, following)),
            'record boundary mismatch')
    sketches = [s for s in model.sketches if s.object_id == operation.profile_id]
    require(len(sketches) == 1 and sketches[0].name == ReadNativeName(profile), 'profile is not bound to its native sketch')
    require(end.FieldsValue.get('f138') is None and end.FieldsValue.get('f90') is None, 'explicit direction reference is outside scope')
    state = ReadDirections(data, operation, feature, end.StartOffset, end.EndOffset, end)
    require(not state['both_directions'] and not state['symmetric'] and state['first_end_condition'] == 0, 'not a single blind extrusion')
    # This checks the referenced datum, its component and the profile's own placement against each other.
    frame = ReadPrismFrame(profile, link.ConfigValue.RootValue, nodes, FrontOnly=False)
    axis = [frame.z_axis.x, frame.z_axis.y, frame.z_axis.z]
    require(all(isfinite(v) for v in axis) and sorted(map(abs, axis)) == [0, 0, 1], 'not a principal plane')
    header = end.StartOffset + ReadTag(data, end.StartOffset).size
    records = [_class_evidence(data, n, definitions, link.ResolvedValue) for n in (node, end, profile)]
    return dict(direction=[float(-v if state['reverse_direction'] else v) + 0.0 for v in axis],
                direction_provenance=dict(stream=STREAM, record_class='moEndSpec_c', record_offset=end.StartOffset, record_end=end.EndOffset,
                                          field='f8c', offset=header + calcsize('<Hii'), length=4, axis=axis, reversed=state['reverse_direction'],
                                          axis_source='datum referenced by the sketch record, which belongs to another feature', records=records))
