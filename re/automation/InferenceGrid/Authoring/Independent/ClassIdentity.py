# SPDX-License-Identifier: MIT
"""Conservative class identity from the source-owned resolved archive graph."""
from functools import lru_cache, partial
from struct import error as StructError

from convert.adapters.solidworks.Container.Archive import ContainerMo, KClassRefKind, KDefinitionKind, ReadTag
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Format import KitResolvedStream
from convert.adapters.solidworks.Core.Adapter import NativePartModel
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
from convert.adapters.solidworks.Archive.Bodies.NormalizeCount import NormalizeCount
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

STREAM = "Contents/Config-0-ResolvedFeatures"
CONFIG = "Contents/Config-0"


def _held(reason, evidence=None):
    return dict(status="held", native_class=None, schema=None, evidence=evidence, reason=reason)


@lru_cache(maxsize=1)
def _source(raw):
    archive = SldprtArchive.from_bytes(raw)
    data = archive.require(STREAM)
    if archive.format_version != 4 or ContainerMo(archive.streams) != 19000 or KitResolvedStream in archive.streams:
        return data, None, {}, "unsupported_archive_generation"
    model = NativePartModel(archive, None)
    try:
        header = ReadHeaderGraph(archive.require(CONFIG + "-ModelHeader"), 19000)
        config = ReadConfigMut(archive.require(CONFIG), 19000, header)
        manager = ReadCmgrMut(archive.require("Contents/CMgr"), 19000)
        link = MakeLinkContext(config, manager)
        context = MakeResolvedCtx(19000, config.MapValue, link, None, ReadSource=link["cmgr_f658"] == 1)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, StructError, OverflowError):
        return data, model, {}, "configuration_map_unavailable"
    cursor = BinaryReader(data)
    base = cursor.ReadUnsigned(4)
    if base != config.MapValue.CounterValue:
        return data, model, {}, "inherited_map_mismatch"
    count, cursor.OffsetValue = ReadCount(data, cursor.OffsetValue)
    count = NormalizeCount(count, "")
    reader = GraphReader(cursor, ArchiveMaps(base, config.MapValue), partial(ReadBodyMut, context))
    definitions, roots = {}, {}
    default_body = reader.BodyReader

    def observe(current, node):
        tag = ReadTag(data, node.StartOffset)
        if tag.kind == KDefinitionKind:
            index = node.IndexValue - 1
            entry = current.MapValue.EntryMap.get(index)
            if entry is not None and entry.EntryValue == node.ClassValue:
                definitions.setdefault(index, []).append(node.StartOffset)
        default_body(current, node)

    reader.BodyReader = observe
    stopped = None
    for _ in range(count):
        start = cursor.OffsetValue
        try:
            tag = ReadTag(data, start)
            entry = reader.MapValue.EntryMap.get(tag.index) if tag.kind == KClassRefKind else None
            before = reader.MapValue.CounterValue
            definition = start if tag.kind == KDefinitionKind else None
            if tag.kind == KClassRefKind and entry is not None:
                offsets = definitions.get(tag.index, ())
                definition = offsets[0] if len(offsets) == 1 else None
            evidence = dict(tag_kind=tag.kind, reference_index=tag.index if tag.kind == KClassRefKind else None,
                            defining_offset=definition, tag_offset=start, stream=STREAM)
            if tag.kind == KClassRefKind and (tag.index >= before or entry is None):
                roots[start + tag.size] = (None, evidence, "class_reference_out_of_range")
                stopped = "typed_prefix_unavailable"
                break
            if tag.kind == KClassRefKind and not isinstance(entry.EntryValue, RuntimeClass):
                roots[start + tag.size] = (None, evidence, "non_class_reference")
                stopped = "typed_prefix_unavailable"
                break
            node = ReadNodeMut(reader)
            if tag.kind in (KDefinitionKind, KClassRefKind):
                roots[start + tag.size] = (node, evidence, None)
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, StructError, OverflowError):
            stopped = "typed_prefix_unavailable"
            break
    return data, model, roots, stopped


def identify_class(raw, native_object_id, span):
    """Resolve a feature-record span; absent or inconsistent typed evidence always holds.

    span is a mapping with stream, offset and length, or a ProvenanceSpan object.
    No known neutral class label is consulted.
    """
    try:
        if type(raw) is not bytes or type(native_object_id) is not int or native_object_id <= 0:
            return _held("invalid_input")
        get = span.get if isinstance(span, dict) else lambda key: getattr(span, key, None)
        stream, start, length = get("stream"), get("offset"), get("length")
        if stream != STREAM or type(start) is not int or type(length) is not int or start < 0 or length <= 0:
            return _held("invalid_record_span")
        data, model, roots, stopped = _source(raw)
        if start + length > len(data):
            return _held("record_span_out_of_range")
        if model is None:
            return _held(stopped or "missing_map")
        owners = [feature for feature in model.features if feature.object_id == native_object_id]
        if len(owners) != 1:
            return _held("ambiguous_native_owner")
        owner = owners[0]
        if owner.native_stream != STREAM or (owner.native_offset, owner.native_end) != (start, start + length):
            return _held("native_owner_span_mismatch")
        found = roots.get(start)
        if found is None:
            return _held(stopped or "typed_owner_not_reached")
        node, evidence, error = found
        if error:
            return _held(error, evidence)
        if not node or node.StartOffset != evidence["tag_offset"] or node.EndOffset is None or node.EndOffset > start + length:
            return _held("typed_owner_span_mismatch", evidence)
        # The bytes after a correctly typed body are exactly the tag of the next record.
        tail = start + length - node.EndOffset
        following = ReadTag(data, node.EndOffset) if tail else None
        if tail and (following.kind not in (KDefinitionKind, KClassRefKind) or following.size != tail):
            return _held("typed_body_ends_before_record", evidence)
        if NativeNodeId(node) != native_object_id or ReadNativeName(node) != owner.name:
            return _held("typed_owner_identity_mismatch", evidence)
        if not isinstance(node.ClassValue, RuntimeClass):
            return _held("missing_runtime_class", evidence)
        if evidence["defining_offset"] is None:
            return _held("missing_class_definition", evidence)
        if evidence["defining_offset"] > evidence["tag_offset"]:
            return _held("class_definition_out_of_range", evidence)
        defining_tag = ReadTag(data, evidence["defining_offset"])
        if (defining_tag.kind != KDefinitionKind or defining_tag.class_name != node.ClassValue.NameValue
                or defining_tag.schema != node.ClassValue.SchemaValue):
            return _held("class_disagrees_with_typed_owner", evidence)
        return dict(status="identified", native_class=node.ClassValue.NameValue,
                    schema=node.ClassValue.SchemaValue, evidence=evidence, reason=None)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, StructError, OverflowError):
        return _held("source_or_map_unavailable")
