"""Read sketch support candidates from completed typed objects at a verified feature boundary."""
from struct import error as StructError

from convert.adapters.solidworks.Container.Archive import ContainerMo, ReadTag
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


def support_plane(link, profile, planes):
    ref = RequireNative(profile.FieldsValue.get("pd_f78"), "moCompRefPlane_c")
    if not (profile.StartOffset < ref.StartOffset < ref.EndOffset <= profile.EndOffset):
        raise ValueError("support reference outside its profile")
    return ref, local_plane(link, ref, profile, planes)


def local_plane(link, ref, owner, planes):
    local = RequireNative(ref.FieldsValue.get("f58"), "moUnitComponent_c").FieldsValue
    if local.get("owner") is not link.ConfigValue.RootValue or local.get("has_ext") != 0:
        raise ValueError("plane reference outside the local part")
    identity = NativeRecord(ref.FieldsValue.get("ff0")).get("f00")
    if type(identity) is not int or identity < 0:
        raise ValueError("invalid plane identity")
    plane, = [n for n in planes if NativeNodeId(n) == identity]
    if plane.EndOffset > owner.StartOffset:
        raise ValueError("expected a preceding plane")
    return plane


def nested_planes(link, planes, bind):
    def offset(node):
        data = RequireNative(node.FieldsValue.get("f6f8"), "moFaceRefPlnData_c")
        ref = RequireNative(NativeRecord(data.FieldsValue.get("f90")).get("f58"), "moCompRefPlane_c")
        if not node.StartOffset < data.StartOffset < ref.StartOffset < ref.EndOffset <= data.EndOffset <= node.EndOffset:
            raise ValueError("offset reference outside plane")
        return local_plane(link, ref, node, planes), ref

    rows = {}
    roots = {}
    for node in sorted(planes, key=lambda n: n.StartOffset):
        data = node.FieldsValue.get("f6f8")
        if getattr(getattr(data, "ClassValue", None), "NameValue", None) != "moFaceRefPlnData_c":
            continue
        parent, ref = offset(node)
        owner, target = bind(node), bind(parent)
        prior = roots.get(target.object_id)
        roots[owner.object_id] = prior or target
        if prior is None:
            continue
        if owner.name in rows or len({owner.name, target.name, prior.name}) != 3:
            raise ValueError("ambiguous nested plane")
        rows[owner.name] = dict(owner_id=owner.object_id, parent=target.name, parent_id=target.object_id,
                                datum=prior.name, datum_id=prior.object_id,
                                owner_span=[node.StartOffset, node.EndOffset],
                                parent_span=[parent.StartOffset, parent.EndOffset],
                                reference_span=[ref.StartOffset, ref.EndOffset])
    return rows


def offset_ancestry(part, model, link, following, planes, bind):
    boss = part.Boss
    profile, = [n for n in link.ResolvedValue.RootsValue if n.IndexValue == boss["profile_object"]]
    owner, = [f for f in model.features if f.object_id == boss["native_feature_id"]]
    if (owner.class_name != "moExtrusion_c" or owner.name != boss["name"]
            or owner.native_offset != boss["offset"] or owner.native_end != boss["end"]
            or following.ClassValue.NameValue != owner.class_name or following.ClassValue.SchemaValue != 1
            or following.IndexValue != boss["object_index"] or following.StartOffset != boss["offset"]
            or not boss["offset"] < boss["profile_ref_offset"] < boss["end"]
            or profile.IndexValue != part.Profile.ObjectIndex or profile.StartOffset != part.Profile.Offset
            or profile.EndOffset != boss["offset"] or NativeNodeId(profile) != part.Profile.FeatureId
            or ReadNativeName(profile) != part.Profile.NameValue):
        raise ValueError("terminal offset owner disagrees with typed profile")
    evidence = profile_chain(link, profile, boss["offset"], planes, bind)
    if (evidence["origin_id"] != part.Origin.FeatureId or evidence["plane_id"] != part.Datum.FeatureId):
        raise ValueError("terminal offset sketch references differ")
    return dict(**evidence, extrusion=owner.name, extrusion_id=owner.object_id,
                extrusion_record=[boss["offset"], boss["end"]], profile_object=profile.IndexValue,
                profile_ref_offset=boss["profile_ref_offset"], from_end_object=boss["from_end_object"])


def origin_chain(link, extrusion, planes, bind):
    from convert.adapters.solidworks.Core.TypedResolved.ReadParents import ReadParents

    parents = ReadParents(extrusion)
    if len(parents) != 1:
        raise ValueError(f"origin chain extrusion requires exactly one profile parent; found {len(parents)}")
    profile, = parents
    evidence = profile_chain(link, profile, extrusion.StartOffset, planes, bind)
    owner = bind(extrusion)
    if owner.native_offset == extrusion.StartOffset:
        evidence["extrusion_record"] = [extrusion.StartOffset, extrusion.EndOffset]
    return dict(**evidence, extrusion=owner.name, extrusion_id=NativeNodeId(extrusion))


def profile_chain(link, profile, owner_start, planes, bind):
    from convert.adapters.solidworks.Core.TypedResolved.BindAnnCentre import (
        LocalPointSlot, ReadOriginComp, ReadOriginPoint, ReadPointValue)
    from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
    from convert.adapters.solidworks.Core.TypedResolved.ReadParents import ReadParents

    RequireNative(profile, "moProfileFeature_c")
    if (not any(profile is n for n in link.ResolvedValue.RootsValue)
            or profile.EndOffset > owner_start or ReadParents(profile)):
        raise ValueError("expected a preceding local extrusion profile without concept parents")
    fields = RequireNative(profile.FieldsValue["pd_f80"], "sgSketch").FieldsValue
    points = NativeRows(fields["points"])
    dims = NativeRecord(fields["dims"])
    relations = NativeRows(dims["log_g2"])
    if len(relations) != 1:
        raise ValueError(f"origin chain profile requires exactly one binary relation; found {len(relations)}")
    relation, = relations
    rule = NativeRecord(relation["d"])
    if (rule["f80"] != 9 or rule["f68"] != 0 or rule["f54"] != 0 or rule["f50"] != -1
            or any(rule[k] is not None for k in ("f28", "ext1", "ext2", "ext3")) or dims.get("log_g3")):
        raise ValueError("expected a single active binary point coincidence")
    handles = [RequireNative(rule[k], "sgPointHandle") for k in ("h1", "h2")]
    slots = [LocalPointSlot(h) for h in handles]
    if len(set(slots)) != 2 or not all(0 <= i < len(points) for i in slots):
        raise ValueError("invalid coincidence operands")
    locals_ = [i for i in slots if points[i]["kind"] == 0]
    proxies = [i for i in slots if points[i]["kind"] == 1]
    if len(locals_) != 1 or len(proxies) != 1:
        raise ValueError(f"origin coincidence requires one local and one proxy point; found {len(locals_)} and {len(proxies)}")
    local, = locals_
    proxy, = proxies
    vertex, peer = (NativeRecord(points[i]["point"]) for i in (local, proxy))
    centre = ReadPointValue(vertex)
    if (vertex["ext"] is not None or vertex["fe4"] != 0 or peer["fe4"] != 6 or peer["f20"] != 1
            or any(type(p["f0c"]) is not int or p["f0c"] <= 0 for p in (vertex, peer))
            or vertex["f0c"] == peer["f0c"] or ReadPointValue(peer) != centre):
        raise ValueError("expected coincident local point and active external peer")
    point_ids = [NativeRecord(row["point"])["f0c"] for row in points]
    if any(point_ids.count(i) != 1 for i in (vertex["f0c"], peer["f0c"])):
        raise ValueError("ambiguous coincidence point identity")
    component = ReadOriginComp(link, peer)
    origin, identity, slot = ReadOriginPoint(link, component, centre)
    if origin.EndOffset > profile.StartOffset or ReadParents(origin):
        raise ValueError("expected a preceding datum without concept parents")
    _, datum = support_plane(link, origin, planes)
    _, support = support_plane(link, profile, planes)
    placement = {}
    if support is not datum:
        from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame

        frames = [ReadPrismFrame(owner, link.ConfigValue.RootValue, {NativeNodeId(target): target},
                                 FrontOnly=False) for owner, target in ((origin, datum), (profile, support))]
        if (centre.point.x != 0 or centre.point.y != 0 or frames[0].origin != frames[1].origin
                or frames[0].z_axis == frames[1].z_axis):
            raise ValueError("distinct datum frames require the same verified zero point")
        placement = dict(datum=bind(datum).name, datum_id=NativeNodeId(datum),
                         normals=[[f.z_axis.x, f.z_axis.y, f.z_axis.z] for f in frames])
    if not all(profile.StartOffset < n.StartOffset < n.EndOffset <= profile.EndOffset
               for n in (*handles, component)):
        raise ValueError("coincidence evidence outside the profile")
    return dict(**placement, profile=bind(profile).name, origin=bind(origin).name,
                plane=bind(support).name, origin_id=identity, origin_slot=slot,
                profile_id=NativeNodeId(profile),
                plane_id=NativeNodeId(support), operand_slots=slots, proxy_slot=proxy, local_slot=local,
                local_point_id=vertex["f0c"], proxy_point_id=peer["f0c"],
                relation_type=rule["f80"], component_span=[component.StartOffset, component.EndOffset],
                handle_spans=[[h.StartOffset, h.EndOffset] for h in handles])


def origin_inputs(chain):
    origin, plane, profile, extrusion = (chain[k] for k in ("origin", "plane", "profile", "extrusion"))
    if len({origin, plane, profile, extrusion}) != 4:
        raise ValueError("ambiguous origin chain")
    datum = chain.get("datum", plane)
    if "datum" in chain and datum in (origin, plane, profile, extrusion):
        raise ValueError("ambiguous datum plane")
    direct = {origin: [datum], profile: sorted([plane, origin]), extrusion: [profile]}
    expanded = {**direct, extrusion: sorted([profile, plane, origin])}
    return direct, expanded


def curve_atom_probe(reader, node, feature, face):
    """Continue the measured concept prefix on a private map using an inherited atom hypothesis."""
    from dataclasses import replace
    from functools import partial
    from convert.adapters.solidworks.Archive.Bodies.BodyUsage import BodyUsage
    from convert.adapters.solidworks.Archive.Bodies.FieldScope import FieldScope
    from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
    from convert.adapters.solidworks.Archive.Bodies.ReadFrame import ReadFrame
    from convert.adapters.solidworks.Archive.Bodies.Reading.ReadFieldsMut import ReadFieldsMut
    from convert.adapters.solidworks.Archive.Bodies.Reading.ReadSchemaMut import ReadSchemaMut
    from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps

    base = reader.BodyReader.args[0]
    wire = "moWireEdgeIdRep_c"
    layouts = dict(base.LayoutsValue)
    if wire in layouts or wire in base.SchemasValue:
        raise ValueError("review existing wire schema before using inherited layout")
    layouts[wire] = layouts["moFromSktEntSurfIdRep_c"]
    virtuals = {("moRefCurve_c", slot): base.VirtualValue["moRefPlane_c", slot] for slot in (1000, 1016)}
    ctx = replace(base, LayoutsValue=layouts, VirtualValue=dict(base.VirtualValue) | virtuals,
                  SchemasValue=dict(base.SchemasValue) | {wire: (1,)}, UsageValue=BodyUsage(),
                  FlagsValue=dict(base.FlagsValue), PendingNodes=list(base.PendingNodes))
    snapshot = reader.MapValue.Snapshot()
    start, boundary = face["unchecked_prefix"]
    cursor = replace(reader.Cursor, LimitValue=boundary)
    local = replace(reader, Cursor=cursor, MapValue=ArchiveMaps(snapshot.CounterValue, snapshot),
                    BodyReader=partial(ReadBodyMut, ctx))
    fields = dict(node.FieldsValue)
    frame = ReadFrame(ctx, local, FieldScope(fields), node, ReadSchemaMut, ReadFieldsMut)
    for schema, parent in (("moFeature_c", "moNode_c.SerializeNode"), ("moModelFeature_c", "moFeature_c"),
                           ("moAtomFeature_c", "moModelFeature_c")):
        first, *rest = layouts[schema]
        if (first.KindValue, first.NameValue) != ("Base", parent):
            raise ValueError("unexpected inherited curve layout")
        ReadFieldsMut(frame, tuple(rest))
    count = fields["f388"]["n"]
    if fields["f368"]["n"] != 0 or not 1 <= count <= 256 or len(fields["f388"]["items"]) != count:
        raise ValueError("unsupported candidate curve edge roster")
    wires = []
    for item in fields["f388"]["items"]:
        edge = RequireNative(item["o"], wire)
        ref = edge.FieldsValue["f10"]
        owner = RequireNative(ref["f10"], "moFR_c").FieldsValue
        file = RequireNative(owner["f08"], "moExtObject_c")
        if (ref["f08"] is not node or owner["f10"]["f00"] != feature.object_id
                or file.IndexValue != face["primary"]["file_ref_object"]
                or not start < edge.StartOffset < edge.EndOffset <= cursor.OffsetValue <= boundary):
            raise ValueError("curve wire identity or boundary differs")
        if wires and edge.StartOffset < wires[-1]["wire_span"][1]:
            raise ValueError("repeated or overlapping wire")
        wires.append(dict(wire_span=[edge.StartOffset, edge.EndOffset], feature_id=owner["f10"]["f00"],
                          time_word=owner["f10"]["f08"], file_ref_object=file.IndexValue, f38=edge.FieldsValue["f38"]))
    return dict(status="held", inheritance="unverified", atom_span=[start, cursor.OffsetValue],
                curve_object=node.IndexValue, remaining_gap=[cursor.OffsetValue, boundary],
                **(wires[0] if count == 1 else dict(wires=wires))), local.MapValue


def curve_face_probe(reader, part, feature, nodes):
    """Test a local array hypothesis without advancing the unresolved curve body."""
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Container.Archive import KDefinitionKind
    from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
    from convert.adapters.solidworks.Resolved.Support.FaceSupport import ReadCompFace

    start = reader.Cursor.OffsetValue
    data = reader.Cursor.BytesValue[:feature.native_end]
    marker = b"\xff\xff\x01\x00\x09\x00suObArray"
    offset = data.find(marker, start)
    if offset < 0 or data.find(marker, offset + 1) >= 0:
        raise ValueError("no unique candidate curve array definition")
    entries = reader.MapValue.EntryMap
    classes = {i: row.EntryValue.NameValue for i, row in entries.items()
               if isinstance(row.EntryValue, RuntimeClass) and row.EntryValue.SchemaValue == 1}
    objects = {i: row.EntryValue.ClassValue.NameValue for i, row in entries.items()
               if isinstance(row.EntryValue, ArchiveNode)}
    # Unknown intervening allocations preclude assigning document indices to local objects.
    # Place scratch allocations beyond every compact reference accepted by these readers.
    cursor = ArchiveCursor(data, offset, 0x10000, classes, objects)
    cursor.TakePointer(("suObArray",), KDefinitionKind, CompactOnly=True)
    if cursor.ReadInts("<H") != (1,):
        raise ValueError("expected one candidate curve face")
    component = ReadCompFace(cursor, 19000, part.IndexValue)
    support = component["occurrence"]
    primary = support["primary"]
    producer, = [node for node in nodes if node.ClassValue.NameValue == "moExtrusion_c"
                 and node.EndOffset <= feature.native_offset and NativeNodeId(node) == primary["feature_id"]]
    caps, selected = match_cap(producer, support)
    return dict(status="held", owner_binding="unverified", target_face="unverified",
                unchecked_prefix=[start, offset], array_span=[offset, cursor.Offset],
                component_span=[component["offset"], cursor.Offset], face_span=[support["offset"], support["end"]],
                producer=ReadNativeName(producer), producer_id=NativeNodeId(producer),
                primary=selected["primary"], ordered_edges=selected["edges"],
                surface_spans=[[row["offset"], row["end"]] for row in [primary, *support["ordered_edges"]]],
                unread_tail=[cursor.Offset, feature.native_end],
                chooser_face=selected["face_object"], opposite_face=next(
                    c["face_object"] for c in caps if c is not selected))


def match_cap(producer, support):
    from convert.adapters.solidworks.Resolved.FaceIdentity import KCapClass, KEdgeClass, SurfaceKey
    from convert.adapters.solidworks.Resolved.Support.SupportPlane import RequireFaceCap

    def choices(key):
        chooser = producer.FieldsValue[key]
        if chooser["f68"] is not producer or chooser["f48"]["n"] != 1:
            raise ValueError("unbound extrusion chooser")
        item, = chooser["f48"]["items"]
        body = RequireNative(item["o"], "moPerBodyChooserData_c")
        pair = body.FieldsValue["f08"]
        if pair["n"] != 2 or len(pair["items"]) != 2:
            raise ValueError("expected two saved extrusion caps")
        return [RequireNative(row["o"], "moFaceRef_c") for row in pair["items"]]

    def slots(face):
        values = face.FieldsValue["f10"]
        if len(values) != 6 or values[-1]["f08"] is not None:
            raise ValueError("unexpected rectangular face roster")
        return [row["f08"] for row in values[:-1]]

    def surface(node, kind):
        data = RequireNative(node, kind).FieldsValue
        if data["f10"]["f08"] is not None or (kind == KCapClass and data["f3c"] != 0):
            raise ValueError("unsupported surface selector")
        ref = RequireNative(data["f10"]["f10"], "moFR_c").FieldsValue
        file = RequireNative(ref["f08"], "moExtObject_c")
        return dict(file_ref_object=file.IndexValue, feature_id=ref["f10"]["f00"],
                    time_word=ref["f10"]["f08"], occurrence=data["f38"])

    caps = []
    for index, (face, alias) in enumerate(zip(choices("f4a8"), choices("f4c0"), strict=True)):
        members = slots(face)
        if any(a is not b for a, b in zip(members, slots(alias), strict=True)):
            raise ValueError("extrusion chooser aliases disagree")
        primary = surface(members[0], KCapClass)
        edges = [surface(item, KEdgeClass) for item in members[1:]]
        if (primary["occurrence"] != index or primary["feature_id"] != NativeNodeId(producer)
                or {item["occurrence"] for item in edges} != {1, 2, 3, 4}
                or any(SurfaceKey(item)[:3] != SurfaceKey(primary)[:3] for item in edges)):
            raise ValueError("inconsistent extrusion face identities")
        caps.append(dict(primary=primary, edges=edges, face_object=face.IndexValue, alias_object=alias.IndexValue))
    if SurfaceKey(caps[0]["primary"])[:3] != SurfaceKey(caps[1]["primary"])[:3]:
        raise ValueError("extrusion caps disagree on source")
    selected, = [cap for cap in caps if SurfaceKey(cap["primary"]) == SurfaceKey(support["primary"])]
    RequireFaceCap({"face": {"component": {"occurrence": support}}}, selected)

    return caps, selected


def cap_binding(producer, support, fields, seam, center):
    from math import dist, isfinite
    from UpToPlaneExtent import ProfilePose, Dot

    caps, selected = match_cap(producer, support)
    axes, shift = ProfilePose(fields["pd_ff0"])
    points = fields["pd_f80"].FieldsValue["points"]

    def local(index):
        pos = points[index]["point"]["pos"]
        return [pos[key] * 1000 for key in ("x", "y")]

    xy = local(center)
    radius = dist(xy, local(seam))
    translation = [value * 1000 for value in shift]
    delta = [v - t for v, t in zip([*xy, 0], translation, strict=True)]
    world = [Dot(delta, column) for column in zip(*axes, strict=True)]
    if not all(isfinite(x) for x in (*world, radius)) or radius <= 0:
        raise ValueError("invalid embedded circle")
    return dict(caps=caps, selected_face_object=selected["face_object"],
                world_to_sketch_axes=[list(axis) for axis in axes], translation_mm=translation,
                center_mm=world, radius_mm=radius)


def hole_probe(archive, data, model, boundary, held, hole):
    from SketchHoleGraphOwner import ReadArchive
    from UpToPlaneExtent import CircleSlots, PlaceProfile

    def bind(producer, support, part, profile, face):
        fields = RequireNative(profile, "moProfileFeature_c").FieldsValue
        sketch = RequireNative(fields["pd_f80"], "sgSketch")
        seam, center = CircleSlots(fields)
        ref = RequireNative(fields["pd_f78"], "moCompRefPlane_c")
        unit = RequireNative(ref.FieldsValue["f58"], "moUnitComponent_c")
        plane = RequireNative(ref.FieldsValue["ff8"], "moRefPlane_c")
        if (unit.FieldsValue["owner"] is not part or unit.FieldsValue["has_ext"]
                or ref.FieldsValue["ff0"]["f00"] != -1 or plane.FieldsValue["f6f8"] is not face
                or not producer.EndOffset == boundary < profile.StartOffset < sketch.StartOffset
                < sketch.EndOffset <= ref.StartOffset
                < plane.StartOffset < face.StartOffset < face.EndOffset <= plane.EndOffset
                <= ref.EndOffset <= profile.EndOffset):
            raise ValueError("unbound nested profile support")
        origin, normal = PlaceProfile(fields, face.FieldsValue["support_frame"])
        return dict(origin_mm=[v * 1000 for v in origin], normal=list(normal),
                    cap=support["primary"], binding=cap_binding(producer, support, fields, seam, center),
                    profile_range=[profile.StartOffset, profile.EndOffset],
                    sketch_range=[sketch.StartOffset, sketch.EndOffset],
                    face_range=[face.StartOffset, face.EndOffset],
                    producer_range=[producer.StartOffset, producer.EndOffset],
                    producer=ReadNativeName(producer), profile=ReadNativeName(profile))

    result, _, _ = ReadArchive(archive, hole.object_id, bind=bind)
    start = result["graph_root"]["binding"]
    producer, = [f for f in model.features if f.object_id == start["cap"]["feature_id"]]
    profile, = [f for f in model.features if f.object_id == result["profile_id"]]
    if (profile.object_id not in held or profile.name != start["profile"] or producer.name != start["producer"]
            or producer.native_end != hole.native_offset or producer.class_name != "moExtrusion_c"
            or result["provenance"]["owner_offset"] != boundary or result["owner_name"] != hole.name
            or not profile.native_stream == producer.native_stream == hole.native_stream == "Contents/Config-0-ResolvedFeatures"
            or not result["provenance"]["owner_end"] <= profile.native_end <= len(data)):
        raise ValueError("nested hole profile conflicts with feature roster")
    return dict(profile_id=profile.object_id, profile=profile.name, producer_id=producer.object_id,
                producer=producer.name, hole_id=hole.object_id, hole=hole.name,
                hole_prefix=[boundary, start["profile_range"][0]], start=start)


def face_probe(archive, data, model, boundary, held):
    from UpToPlaneExtent import ReadStart

    payload = boundary + ReadTag(data, boundary).size
    holes = [f for f in model.features if f.class_name == "moSketchHole" and f.native_offset == payload]
    if holes:
        hole, = holes
        return hole_probe(archive, data, model, boundary, held, hole)
    profiles = [f for f in model.features if f.object_id in held and f.native_offset == payload]
    if len(profiles) != 1:
        raise ValueError("no unique deferred profile at the extrusion boundary")
    profile, = profiles
    producers = [f for f in model.features if f.class_name == "moExtrusion_c" and f.native_end == payload]
    if len(producers) != 1:
        raise ValueError("no unique extrusion adjacent to the deferred profile")
    producer, = producers
    if (profile.native_stream != "Contents/Config-0-ResolvedFeatures"
            or producer.native_stream != profile.native_stream
            or not payload < profile.native_end <= len(data)):
        raise ValueError("deferred sketch belongs to a different stream or range")
    start = ReadStart(archive, data, profile, producer, profile.native_end, bind=cap_binding)
    if start["profile_range"][0] != boundary:
        raise ValueError("face sketch boundary differs")
    return dict(profile_id=profile.object_id, profile=profile.name,
                producer_id=producer.object_id, producer=producer.name, start=start)


def trace_manager(link, result):
    root = link.ConfigValue.RootValue
    manager = root.FieldsValue.get("f13f8")
    if manager is not None:
        from convert.adapters.solidworks.Archive.Config.Members.CfgMemberTypes import KExplViewClass
        from convert.adapters.solidworks.Archive.Config.Members.CheckCfgOwner import CheckCfgOwner
        if (root.ClassValue.NameValue == "moPart_c" and root.ClassValue.SchemaValue == 1
                and manager.ClassValue == KExplViewClass and manager.FieldsValue["f60"]["tail"] == 0
                and manager.EndOffset is not None and manager.StartOffset < manager.EndOffset):
            CheckCfgOwner(manager)
            result["empty_exploded_views"] = dict(id=manager.FieldsValue["f08"],
                                                  config_span=[manager.StartOffset, manager.EndOffset])


def read_supports(raw):
    archive = SldprtArchive.from_bytes(raw)
    result = archive_supports(archive, inventory=True)
    result["archive_scope"] = dict(format_version=archive.format_version, generation=ContainerMo(archive.streams))
    return result


def archive_supports(archive, *, inventory=False, independent_origin=False):
    from convert.adapters.solidworks.Archive.Bodies.BodyUnsupported import BodyUnsupported
    model = NativePartModel(archive, None)
    data = archive.require("Contents/Config-0-ResolvedFeatures")
    nodes = []
    roots = []
    stop = None
    expected = [s.object_id for s in model.sketches if s.support_source == "stream-order"]
    ends = [f.native_end for f in model.features if f.object_id in expected]
    if len(ends) != len(expected):
        raise ValueError("fallback sketch feature roster differs")
    boundary = max(ends, default=None)

    class PrefixComplete(Exception):
        pass

    deferred = completed_extrusion = offset_part = None

    def observe(reader, node):
        nonlocal completed_extrusion
        if stop is not None:
            return
        if offset_part and reader.NestingDepth == 1 and node.StartOffset == offset_part.Boss["offset"]:
            if any(n.EndOffset is None for n in nodes):
                raise ValueError("open node at offset extrusion boundary")
            raise PrefixComplete(reader, node)
        if (reader.NestingDepth == 1 and roots
                and roots[-1].ClassValue.NameValue == "moExtrusion_c"
                and roots[-1].EndOffset == node.StartOffset and all(n.EndOffset is not None for n in nodes)):
            if boundary is None:
                raise PrefixComplete(reader, node)
            if completed_extrusion is None:
                completed_extrusion = node.StartOffset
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
        if reader.NestingDepth == 1:
            roots.append(node)

    for attempt in range(2):
        try:
            link = ReadNativeLink(archive, 0, ReadSource=None, ObserveBody=observe)
        except BodyUnsupported as exc:
            if attempt or not independent_origin:
                raise
            if completed_extrusion is None:
                if (boundary is not None or not roots or roots[-1].ClassValue.NameValue != "moExtrusion_c"
                        or nodes[-1].ClassValue.NameValue != "moFromEndSpec_c"
                        or nodes[-1].ClassValue.SchemaValue != 1 or nodes[-1].FieldsValue.get("t") != 5):
                    raise
                from convert.adapters.solidworks.Container.Archive import ContainerMo
                from convert.adapters.solidworks.Container.Format import KitResolvedStream
                from convert.adapters.solidworks.Resolved.RectanglePart import ReadRectPart

                generation = ContainerMo(archive.streams)
                if archive.format_version != 4 or generation != 19000 or KitResolvedStream in archive.streams:
                    raise
                offset_part = ReadRectPart(archive.require("Contents/Config-0"), data, generation,
                                           HeaderData=archive.streams.get("Contents/Config-0-ModelHeader"))
                boss = offset_part.Boss
                if (not offset_part.IsTerminalBaseBoss or not boss or boss["start_mode"] != 5
                        or boss["stream_end"] != len(data) or boss["offset"] != roots[-1].StartOffset
                        or boss["from_end_object"] != nodes[-1].IndexValue):
                    raise
                completed_extrusion = boss["offset"]
            else:
                deferred = dict(reason=str(exc)[:240], profile_ids=expected)
            # Replay only the closed prefix with a fresh object map.
            expected, boundary = [], None
            nodes.clear()
            roots.clear()
            continue
        except PrefixComplete as exc:
            reader, following = exc.args
            if attempt and following.StartOffset != completed_extrusion:
                raise ValueError("extrusion boundary changed on replay") from exc
        else:
            if attempt:
                raise ValueError("extrusion boundary missing on replay")
            break
        from types import SimpleNamespace
        from convert.adapters.solidworks.Archive.Resolved.FindModelRoot import FindModelRoot
        # Expose only actual completed roots and the inherited part to the existing point checks.
        link = SimpleNamespace(ConfigValue=SimpleNamespace(RootValue=FindModelRoot(reader.MapValue.Snapshot())),
                               ResolvedValue=SimpleNamespace(RootsValue=tuple(roots)))
        stop = dict(reason="completed fallback profiles" if expected else "completed extrusion", offset=following.StartOffset)
        break
    limit = len(data) if stop is None else stop["offset"]

    def bind(node):
        identity = NativeNodeId(node)
        feature, = [f for f in model.features if f.object_id == identity]
        start, end = node.StartOffset, node.EndOffset
        tag = ReadTag(data, start)
        payload = start + tag.size
        framed = (tag.kind == "definition" and tag.class_name == feature.class_name == "moExtrusion_c"
                  and node.ClassValue.NameValue == tag.class_name and node.ClassValue.SchemaValue == tag.schema == 1
                  and stop is None and link.ResolvedValue.RootsValue[-1] is node
                  and feature.native_offset == start and feature.native_end == end
                  and feature.data == data[payload:])
        if not (ReadNativeName(node) == feature.name and (framed or payload == feature.native_offset)
                and start < end <= limit and end <= feature.native_end):
            raise ValueError("typed feature disagrees with neutral identity or boundary")
        return feature

    planes = [n for n in nodes if n.ClassValue.NameValue == "moRefPlane_c"]
    rows = {}
    for profile in nodes:
        if deferred or profile.ClassValue.NameValue != "moProfileFeature_c":
            continue
        owner = bind(profile)
        sketch, = [s for s in model.sketches if s.object_id == owner.object_id]
        if sketch.support_source != "stream-order":
            continue
        ref, plane = support_plane(link, profile, planes)
        identity = NativeNodeId(plane)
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
    if offset_part:
        stop["reason"] = "completed profile before independently parsed offset extrusion"
        result["origin_chains"] = [offset_ancestry(offset_part, model, link, following, planes, bind)]
    if deferred:
        result["support_hold"] = deferred
        try:
            result["cap_probe"] = face_probe(archive, data, model, stop["offset"], deferred["profile_ids"])
        except (ImportError, ValueError, TypeError, KeyError, AttributeError, IndexError, RuntimeError,
                OSError, StructError, OverflowError) as exc:
            deferred["cap_probe_hold"] = str(exc)[:240]
    if inventory:
        try:
            trace_manager(link, result)
        except (ImportError, ValueError, AttributeError, KeyError, TypeError) as exc:
            result["manager_hold"] = str(exc)[:240]
    for extrusion in roots:
        kind = extrusion.ClassValue.NameValue
        if kind != "moExtrusion_c" and not (kind == "moExtruThin_c" and stop is None):
            continue
        try:
            if kind == "moExtruThin_c":
                RequireNative(extrusion, kind)
                RequireNative(extrusion.FieldsValue["f868"], "moThinSpec_c")
                if bind(extrusion).class_name != kind:
                    raise ValueError("thin extrusion class differs from the native record")
            chain = origin_chain(link, extrusion, planes, bind)
            if kind == "moExtruThin_c":
                chain["thin_object"] = [extrusion.StartOffset, extrusion.EndOffset]
            result.setdefault("origin_chains", []).append(chain)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
            result.setdefault("origin_holds", []).append(dict(offset=extrusion.StartOffset, reason=str(exc)[:240]))
    if expected and stop and following.ClassValue.NameValue == "moRefCurve_c" and following.ClassValue.SchemaValue == 1:
        try:
            result["curve_source"] = curve_source(reader, following, model, nodes, rows)
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            result["curve_source_hold"] = dict(error=type(exc).__name__, reason=str(exc)[:300])
        try:
            nested = nested_planes(link, planes, bind)
            if nested:
                result["nested_planes"] = nested
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
            result["plane_parent_hold"] = dict(error=type(exc).__name__, reason=str(exc)[:300] or type(exc).__name__)
        if inventory and "curve_source" in result:
            from convert.adapters.solidworks.Container.Archive import ArchiveError
            try:
                feature, = [f for f in model.features if f.object_id == NativeNodeId(following)]
                result["curve_face_probe"] = curve_face_probe(reader, link.ConfigValue.RootValue, feature, nodes)
            except (ArchiveError, ValueError, TypeError, KeyError, AttributeError, IndexError, StructError) as exc:
                result["curve_face_probe"] = dict(status="held", reason=str(exc)[:240])
            else:
                try:
                    from CurveGeometry import inspect
                    result["curve_geometry_probe"] = inspect(data, result["curve_face_probe"]["unread_tail"])
                except (ImportError, ValueError, TypeError, KeyError, IndexError, OverflowError, StructError) as exc:
                    result["curve_geometry_probe"] = dict(status="held", reason=str(exc)[:240])
                try:
                    result["curve_atom_probe"], atom_map = curve_atom_probe(
                        reader, following, feature, result["curve_face_probe"])
                    geometry = result["curve_geometry_probe"]
                    if "gaps" in geometry:
                        atom = result["curve_atom_probe"]
                        roster = atom.get("wires", [atom])
                        count = len(geometry.get("segments", [None]))
                        if len(roster) != count:
                            raise ValueError("wire count differs from geometry")
                        from CurveGeometry import repeated_face
                        try:
                            if sorted(wire["f38"] for wire in roster) != list(range(1, count + 1)):
                                raise ValueError("wire identifiers differ from expected inter-frame ordinals")
                            geometry["face_alias"] = repeated_face(
                                data, atom_map, link.ConfigValue.RootValue.IndexValue, result["curve_face_probe"], geometry)
                        except (ArchiveError, ValueError, TypeError, KeyError, AttributeError, IndexError, StructError) as exc:
                            geometry["face_alias"] = dict(status="held", reason=str(exc)[:240])
                except (ValueError, TypeError, KeyError, AttributeError, IndexError, StructError) as exc:
                    result["curve_atom_probe"] = dict(status="held", reason=str(exc)[:240])
    return result
