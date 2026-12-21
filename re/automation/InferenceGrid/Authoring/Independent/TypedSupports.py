"""Read sketch support candidates from completed typed objects before a projected curve."""
from convert.adapters.solidworks.Archive.Bodies.BodyUnsupported import BodyUnsupported
from convert.adapters.solidworks.Container.Archive import ReadTag
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Adapter import NativePartModel
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative


def read_supports(raw):
    archive = SldprtArchive.from_bytes(raw)
    model = NativePartModel(archive, None)
    data = archive.require("Contents/Config-0-ResolvedFeatures")
    nodes = []
    stop = None
    try:
        ReadNativeLink(archive, 0, ReadSource=None, ObserveBody=lambda reader, node: nodes.append(node))
    except BodyUnsupported as exc:
        if str(exc) != "unsupported SOLIDWORKS body class moRefCurve_c schema 1" or not nodes:
            raise
        last = RequireNative(nodes[-1], "moRefCurve_c")
        if last.EndOffset is not None or any(n.EndOffset is None for n in nodes[:-1]):
            raise
        stop = dict(reason=str(exc), offset=last.StartOffset)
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
    expected = [s.object_id for s in model.sketches if s.support_source == "stream-order"]
    if sorted(expected) != sorted(r["profile_id"] for r in rows.values()):
        raise ValueError("incomplete typed coverage for fallback sketches")
    return dict(stop=stop, supports=rows)
