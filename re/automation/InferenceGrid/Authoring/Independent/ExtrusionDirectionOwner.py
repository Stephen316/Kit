# SPDX-License-Identifier: MIT
"""Identify a narrowly typed, local single-blind boss direction; never publish a rule."""
from hashlib import sha256
from math import isfinite
from struct import calcsize, error as StructError

from BossDirectionState import ReadDirections
from SketchExternalRef import STREAM, _class_evidence, _graph
from convert.adapters.solidworks.Container.Archive import ReadTag
from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.ReadParents import ReadParents
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative


def identify_direction(raw, feature_id):
    """Return a source-bound candidate for a native integer feature ID, or hold."""
    try:
        if type(raw) is not bytes or type(feature_id) is not int or feature_id <= 0:
            raise ValueError('expected source bytes and a positive native feature ID')
        data, model, link, _, definitions = _graph(raw)
        features = [f for f in model.features if f.object_id == feature_id]
        operations = [o for o in model.operations if o.object_id == feature_id]
        if len(features) != 1 or len(operations) != 1:
            raise ValueError('missing or ambiguous native owner')
        feature, = features
        operation, = operations
        if (model.active_configuration_id != 0 or feature.class_name != 'moExtrusion_c'
                or operation.kind != 'join' or operation.family_code != 320
                or operation.operation_code != 0 or operation.schema_code not in (64, 192)
                or feature.native_stream != STREAM or operation.native_stream != STREAM):
            raise ValueError('outside ordinary local boss scope')
        nodes = IndexFeatures(link)
        node = RequireNative(nodes[feature_id], 'moExtrusion_c')
        owner = ReadExtrude(link, node, nodes)
        profile, end = owner.ProfileValue, owner.EndValue
        if (node.ClassValue.SchemaValue != 1 or profile.ClassValue.SchemaValue != 1
                or end.ClassValue.SchemaValue != 1 or ReadParents(node) != (profile,)
                or NativeNodeId(profile) != operation.profile_id
                or operation.dependencies != (operation.profile_id,)
                or ReadNativeName(node) != feature.name
                or node.StartOffset + ReadTag(data, node.StartOffset).size != feature.native_offset
                or node.EndOffset > feature.native_end or profile.EndOffset > node.StartOffset):
            raise ValueError('owner, parent or record boundary mismatch')
        sketches = [s for s in model.sketches if s.object_id == operation.profile_id]
        if len(sketches) != 1 or sketches[0].name != ReadNativeName(profile):
            raise ValueError('profile is not uniquely bound to its native sketch')
        if end.FieldsValue.get('f138') is not None or end.FieldsValue.get('f90') is not None:
            raise ValueError('explicit direction or piece reference is outside scope')
        direction = ReadDirections(data, operation, feature, end.StartOffset, end.EndOffset, end)
        if direction['both_directions'] or direction['symmetric'] or direction['first_end_condition'] != 0:
            raise ValueError('not a single blind extrusion')
        ref = RequireNative(profile.FieldsValue.get('pd_f78'), 'moCompRefPlane_c')
        plane_id = NativeRecord(ref.FieldsValue.get('ff0')).get('f00')
        plane = RequireNative(nodes[plane_id], 'moRefPlane_c')
        if not (profile.StartOffset < ref.StartOffset < ref.EndOffset <= profile.EndOffset
                and plane.EndOffset <= profile.StartOffset):
            raise ValueError('support reference boundary mismatch')
        frame = ReadPrismFrame(profile, link.ConfigValue.RootValue, nodes)
        axis = [frame.z_axis.x, frame.z_axis.y, frame.z_axis.z]
        origin = [frame.origin.x, frame.origin.y, frame.origin.z]
        if not all(isfinite(v) for v in axis + origin):
            raise ValueError('nonfinite typed frame')
        classes = [_class_evidence(data, n, definitions, link.ResolvedValue)
                   for n in (node, end, profile, ref, plane)]
        header = end.StartOffset + ReadTag(data, end.StartOffset).size
        reverse_offset = header + calcsize('<Hii')
        reverse = direction['reverse_direction']
        return dict(status='identified', feature_id=feature_id, profile_id=operation.profile_id,
                    axis=axis, reversed=reverse, effective_direction=[-x if reverse else x for x in axis],
                    origin_mm=origin, evidence=dict(source_sha256=sha256(raw).hexdigest(), stream=STREAM,
                    classes=classes, plane_id=plane_id, reverse_field='f8c', reverse_offset=reverse_offset,
                    reverse_length=4, normal_source='typed local datum and matching profile transform'),
                    reason=None, native_acceptance='not_established')
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, StructError, OverflowError, StopIteration) as exc:
        return dict(status='held', feature_id=feature_id, reason=str(exc) or type(exc).__name__,
                    evidence=None, native_acceptance='not_established')
