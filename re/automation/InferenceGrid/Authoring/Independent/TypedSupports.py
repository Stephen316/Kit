"""Read sketch support candidates from completed typed objects at a verified feature boundary."""
from convert.adapters.solidworks.Container.Archive import ReadTag
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Adapter import NativePartModel
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative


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
        if boundary is not None and nodes and nodes[-1].EndOffset is not None:
            start = node.StartOffset
            if start + ReadTag(data, start).size == boundary:
                if (any(n.EndOffset is None for n in nodes)
                        or sum(f.native_offset == boundary for f in model.features) != 1
                        or not any(n.EndOffset == start and n.ClassValue.NameValue == "moProfileFeature_c"
                                   and NativeNodeId(n) in expected for n in nodes)):
                    raise ValueError("incomplete typed profile at feature boundary")
                raise PrefixComplete(start)
        nodes.append(node)

    try:
        ReadNativeLink(archive, 0, ReadSource=None, ObserveBody=observe)
    except PrefixComplete as exc:
        stop = dict(reason="completed fallback profiles", offset=exc.args[0])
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
    return dict(stop=stop, supports=rows)
