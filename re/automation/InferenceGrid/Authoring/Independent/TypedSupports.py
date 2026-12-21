"""Read sketch support candidates from completed typed objects at a verified feature boundary."""
from convert.adapters.solidworks.Container.Archive import ReadTag
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Adapter import NativePartModel
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative


def curve_source(reader, node, model, nodes, supports):
    from functools import partial
    from convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut import ReadObserved
    from convert.adapters.solidworks.Archive.Bodies.FieldScope import FieldScope
    from convert.adapters.solidworks.Archive.Bodies.ReadFrame import ReadFrame
    from convert.adapters.solidworks.Archive.Bodies.Reading.ReadFieldsMut import ReadFieldsMut
    from convert.adapters.solidworks.Archive.Bodies.Reading.ReadSchemaMut import ReadSchemaMut

    hook = reader.BodyReader
    if not isinstance(hook, partial) or hook.func is not ReadObserved:
        raise ValueError("unrecognized resolved archive context")
    start = reader.Cursor.OffsetValue
    frame = ReadFrame(hook.args[0], reader, FieldScope(node.FieldsValue), node, ReadSchemaMut, ReadFieldsMut)
    for schema in ("moConcept_c.SerializeLWData", "moConcept_c.SerializeResolvedData"):
        ReadSchemaMut(frame, schema)
    end = reader.Cursor.OffsetValue
    feature, = [f for f in model.features if f.object_id == NativeNodeId(node)]
    if not (feature.name == ReadNativeName(node) and start == feature.native_offset < end < feature.native_end):
        raise ValueError("curve prefix disagrees with neutral identity or boundary")
    refs = NativeRecord(node.FieldsValue.get("f60"))
    listing = NativeRecord(refs.get("list"))
    if refs["tail"] != 0 or listing["n"] != 1:
        raise ValueError("expected one resolved curve source")
    item, = listing["items"]
    profile = RequireNative(item["o"], "moProfileFeature_c")
    source = ReadNativeName(profile)
    if not (any(profile is n for n in nodes) and source in supports
            and supports[source]["profile_id"] == NativeNodeId(profile)
            and profile.EndOffset <= node.StartOffset and profile.IndexValue < node.IndexValue):
        raise ValueError("curve source is not a bound preceding sketch")
    return dict(owner=feature.name, owner_id=feature.object_id, source=source,
                source_id=NativeNodeId(profile), archive_index=profile.IndexValue,
                prefix_span=[node.StartOffset, end], suffix="unread")


def read_supports(raw):
    return archive_supports(SldprtArchive.from_bytes(raw))


def archive_supports(archive):
    model = NativePartModel(archive, None)
    data = archive.require("Contents/Config-0-ResolvedFeatures")
    nodes = []
    stop = None
    expected = [s.object_id for s in model.sketches if s.support_source == "stream-order"]
    ends = [f.native_end for f in model.features if f.object_id in expected]
    if len(ends) != len(expected):
        raise ValueError("fallback sketch feature roster differs")
    boundary = max(ends, default=None)

    class PrefixComplete(Exception):
        pass

    def observe(reader, node):
        if stop is not None:
            return
        if boundary is not None and nodes and nodes[-1].EndOffset is not None:
            start = node.StartOffset
            if start + ReadTag(data, start).size == boundary:
                if (any(n.EndOffset is None for n in nodes)
                        or sum(f.native_offset == boundary for f in model.features) != 1
                        or not any(n.EndOffset == start and n.ClassValue.NameValue == "moProfileFeature_c"
                                   and NativeNodeId(n) in expected for n in nodes)):
                    raise ValueError("incomplete typed profile at feature boundary")
                raise PrefixComplete(reader, node)
        nodes.append(node)

    try:
        ReadNativeLink(archive, 0, ReadSource=None, ObserveBody=observe)
    except PrefixComplete as exc:
        reader, following = exc.args
        stop = dict(reason="completed fallback profiles", offset=following.StartOffset)
    limit = len(data) if stop is None else stop["offset"]

    def bind(node):
        identity = NativeNodeId(node)
        feature, = [f for f in model.features if f.object_id == identity]
        start, end = node.StartOffset, node.EndOffset
        if not (ReadNativeName(node) == feature.name and start + ReadTag(data, start).size == feature.native_offset
                and start < end <= limit and end <= feature.native_end):
            raise ValueError("typed feature disagrees with neutral identity or boundary")
        return feature

    planes = [n for n in nodes if n.ClassValue.NameValue == "moRefPlane_c"]
    rows = {}
    for profile in nodes:
        if profile.ClassValue.NameValue != "moProfileFeature_c":
            continue
        owner = bind(profile)
        sketch, = [s for s in model.sketches if s.object_id == owner.object_id]
        if sketch.support_source != "stream-order":
            continue
        ref = RequireNative(profile.FieldsValue.get("pd_f78"), "moCompRefPlane_c")
        if not (profile.StartOffset < ref.StartOffset < ref.EndOffset <= profile.EndOffset):
            raise ValueError("support reference outside its profile")
        identity = NativeRecord(ref.FieldsValue.get("ff0")).get("f00")
        if type(identity) is not int or identity < 0:
            raise ValueError("invalid plane identity")
        matches = [n for n in planes if NativeNodeId(n) == identity]
        plane, = matches
        target = bind(plane)
        if plane.EndOffset > profile.StartOffset or owner.name in rows:
            raise ValueError("expected a unique profile and a preceding plane")
        prior, = [f for f in model.features if f.object_id == sketch.support_plane_id]
        rows[owner.name] = dict(profile_id=owner.object_id, plane_id=identity, plane=target.name,
                                prior_plane=prior.name, prior_id=sketch.support_plane_id, prior_source=sketch.support_source,
                                profile_span=[profile.StartOffset, profile.EndOffset],
                                reference_span=[ref.StartOffset, ref.EndOffset],
                                plane_span=[plane.StartOffset, plane.EndOffset])
    if sorted(expected) != sorted(r["profile_id"] for r in rows.values()):
        raise ValueError("incomplete typed coverage for fallback sketches")
    result = dict(stop=stop, supports=rows)
    if stop and following.ClassValue.NameValue == "moRefCurve_c" and following.ClassValue.SchemaValue == 1:
        try:
            result["curve_source"] = curve_source(reader, following, model, nodes, rows)
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            result["curve_source_hold"] = dict(error=type(exc).__name__, reason=str(exc)[:300])
    return result
