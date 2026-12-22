# SPDX-License-Identifier: MIT
"""Conservative source-bound identification of native external sketch points."""
from dataclasses import replace
from functools import lru_cache
from struct import error as StructError

from convert.adapters.solidworks.Archive.Bodies.CheckBodyMut import CheckBodyMut
from convert.adapters.solidworks.Archive.Bodies.FieldScope import FieldScope
from convert.adapters.solidworks.Archive.Bodies.NormalizeCount import NormalizeCount
from convert.adapters.solidworks.Archive.Bodies.ReadFrame import ReadFrame
from convert.adapters.solidworks.Archive.Bodies.Reading.ReadCountMut import ReadCountMut
from convert.adapters.solidworks.Archive.Bodies.Reading.ReadFieldsMut import ReadFieldsMut
from convert.adapters.solidworks.Archive.Bodies.Reading.ReadSchemaMut import ReadSchemaMut
from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
from convert.adapters.solidworks.Archive.Config.MakeLinkContext import MakeLinkContext
from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
from convert.adapters.solidworks.Archive.Counts.ReadCount import ReadCount
from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
from convert.adapters.solidworks.Archive.Reading.GraphReader import GraphReader
from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
from convert.adapters.solidworks.Archive.Resolved.MakeResolvedCtx import MakeResolvedCtx
from convert.adapters.solidworks.Archive.Resolved.ResolvedGraph import ResolvedGraph
from convert.adapters.solidworks.Container.Archive import ContainerMo, KClassRefKind, KDefinitionKind, ReadTag
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Format import KitResolvedStream
from convert.adapters.solidworks.Core.Adapter import NativePartModel
from convert.adapters.solidworks.Core.TypedResolved.BindAnnCentre import ReadOriginComp, ReadOriginPoint, ReadPointValue
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative

STREAM = 'Contents/Config-0-ResolvedFeatures'


@lru_cache(maxsize=1)
def _graph(raw):
    archive = SldprtArchive.from_bytes(raw)
    if archive.format_version != 4 or ContainerMo(archive.streams) != 19000 or KitResolvedStream in archive.streams:
        raise ValueError('unsupported archive generation')
    model = NativePartModel(archive, None)
    name = 'Contents/Config-0'
    header = ReadHeaderGraph(archive.require(name + '-ModelHeader'), 19000)
    config = ReadConfigMut(archive.require(name), 19000, header)
    manager = ReadCmgrMut(archive.require('Contents/CMgr'), 19000)
    context = MakeLinkContext(config, manager)
    body = MakeResolvedCtx(19000, config.MapValue, context, None, ReadSource=context['cmgr_f658'] == 1)
    data = archive.require(STREAM)
    cursor = BinaryReader(data)
    base = cursor.ReadUnsigned(4)
    if base != config.MapValue.CounterValue:
        raise ValueError('inherited archive map mismatch')
    count, cursor.OffsetValue = ReadCount(data, cursor.OffsetValue)
    count = NormalizeCount(count, '')
    point_spans, definitions = {}, {}

    def fields(frame, rules):
        for rule in rules:
            if frame.NodeValue.ClassValue.NameValue == 'sgSketch' and rule.KindValue == 'Array' and rule.NameValue == 'points':
                n = ReadCountMut(frame, rule)
                items = []
                for i in range(n):
                    values = {}
                    start = cursor.OffsetValue
                    scope = FieldScope(values, frame.ScopeValue, i)
                    fields(replace(frame, ScopeValue=scope), rule.BodyValue)
                    end = cursor.OffsetValue
                    point_spans[(frame.NodeValue.IndexValue, i)] = (start, end)
                    items.append(values)
                frame.ScopeValue.FieldsValue[rule.NameValue] = items
            else:
                ReadFieldsMut(frame, (rule,))

    def read_body(reader, node):
        tag = ReadTag(data, node.StartOffset)
        if tag.kind == KDefinitionKind:
            definitions[node.IndexValue - 1] = node.StartOffset
        schema = CheckBodyMut(body, node)
        frame = ReadFrame(body, reader, FieldScope(node.FieldsValue), node, ReadSchemaMut, fields)
        ReadSchemaMut(frame, schema)

    reader = GraphReader(cursor, ArchiveMaps(base, config.MapValue), read_body)
    roots = tuple(ReadNodeMut(reader) for _ in range(count))
    graph = ResolvedGraph(roots, None, reader.MapValue.Snapshot(), base, 19000, context, {})
    return data, model, NativeLink(config, graph, name, STREAM, context['cmgr_f658'] == 1), point_spans, definitions


def _class_evidence(data, node, definitions, graph):
    if not isinstance(node.ClassValue, RuntimeClass) or node.StartOffset is None or node.EndOffset is None:
        raise ValueError('untyped object')
    tag = ReadTag(data, node.StartOffset)
    index = node.IndexValue - 1 if tag.kind == KDefinitionKind else tag.index
    if tag.kind not in (KDefinitionKind, KClassRefKind) or index not in definitions:
        raise ValueError('class definition unavailable')
    entry = next(e for e in graph.MapValue.EntriesValue if e.IndexValue == index)
    defining = ReadTag(data, definitions[index])
    if entry.EntryValue != node.ClassValue or defining.kind != KDefinitionKind or defining.class_name != node.ClassValue.NameValue or defining.schema != node.ClassValue.SchemaValue:
        raise ValueError('class identity mismatch')
    return dict(name=node.ClassValue.NameValue, schema=node.ClassValue.SchemaValue, tag_kind=tag.kind,
                tag_offset=node.StartOffset, definition_offset=definitions[index], class_index=index,
                start=node.StartOffset, end=node.EndOffset)


def identify_external_reference(raw, sketch_id, span):
    """Identify a single source-bound marker, otherwise return a held reason."""
    try:
        if type(raw) is not bytes or type(sketch_id) is not int or sketch_id <= 0 or not isinstance(span, dict):
            raise ValueError('invalid input')
        start, length = span.get('offset'), span.get('length')
        if span.get('stream') != STREAM or span.get('record_kind') != 'sketch-native-marker' or type(start) is not int or type(length) is not int or start < 0 or length <= 0:
            raise ValueError('invalid provenance span')
        data, model, link, point_spans, definitions = _graph(raw)
        if start + length > len(data):
            raise ValueError('provenance span outside stream')
        sketch, = [s for s in model.sketches if s.object_id == sketch_id and s.native_stream == STREAM]
        marker, = [m for m in sketch.markers if m.offset == start and m.length == length and m.PointSlot is None and m.OriginOwner is None]
        profile, = [n for n in link.ResolvedValue.RootsValue if n is not None and n.ClassValue.NameValue == 'moProfileFeature_c' and NativeNodeId(n) == sketch_id]
        if ReadNativeName(profile) != sketch.name or not (profile.StartOffset <= start < start + length <= sketch.native_end):
            raise ValueError('sketch owner mismatch')
        native_sketch = RequireNative(profile.FieldsValue.get('pd_f80'), 'sgSketch')
        rows = native_sketch.FieldsValue['points']
        candidates = [(i, NativeRecord(row['point']), point_spans[(native_sketch.IndexValue, i)]) for i, row in enumerate(rows)
                      if point_spans[(native_sketch.IndexValue, i)][0] <= start < point_spans[(native_sketch.IndexValue, i)][1]
                      and row['kind'] == 1]
        slot, point, (point_start, point_end) = candidates[0] if len(candidates) == 1 else (_ for _ in ()).throw(ValueError('ambiguous typed point'))
        if marker.object_index != point.get('f0c') or start + length < point_end:
            raise ValueError('marker does not bind typed point boundary')
        ext = RequireNative(point.get('ext'), 'sgExtEnt_c')
        wrapper = RequireNative(ext.FieldsValue.get('f08'), 'moSketchExtRef_w')
        component = RequireNative(wrapper.FieldsValue.get('f58'), 'moCompSketchEntHandle_c')
        if not point_start <= ext.StartOffset < ext.EndOffset <= point_end:
            raise ValueError('external object outside typed point')
        backup = RequireNative(wrapper.FieldsValue.get('fb8'), 'moPointBackedUpData_c')
        handle = RequireNative(component.FieldsValue.get('f0f8'), 'sgPointHandle')
        if not (ext.StartOffset <= wrapper.StartOffset < wrapper.EndOffset <= ext.EndOffset
                and wrapper.StartOffset <= component.StartOffset < component.EndOffset <= wrapper.EndOffset
                and wrapper.StartOffset <= backup.StartOffset < backup.EndOffset <= wrapper.EndOffset
                and component.StartOffset <= handle.StartOffset < handle.EndOffset <= component.EndOffset):
            raise ValueError('nested typed reference boundary mismatch')
        classes = [_class_evidence(data, n, definitions, link.ResolvedValue)
                   for n in (ext, wrapper, component, backup, handle)]
        component = ReadOriginComp(link, point)
        origin, owner_id, owner_slot = ReadOriginPoint(link, component, ReadPointValue(point))
        owner_name = ReadNativeName(origin)
        label = ext.FieldsValue.get('f28')
        if label != f'Point{owner_slot + 1}@{owner_name}':
            raise ValueError('reference name disagrees with typed target')
        if origin.EndOffset > profile.StartOffset:
            raise ValueError('target is not a preceding feature')
        return dict(status='identified', target_owner=owner_name, target_owner_id=owner_id, target_kind='point',
                    target_slot=owner_slot, evidence=dict(stream=STREAM, marker=[start, start + length],
                    typed_point=[point_start, point_end], point_slot=slot, classes=classes,
                    target=[origin.StartOffset, origin.EndOffset], target_name=label), reason=None)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, StructError, OverflowError, StopIteration) as exc:
        return dict(status='held', target_owner=None, target_kind=None, evidence=None, reason=str(exc))
