"""Rebuild one saved ordinary Front blind prism and its retained rollback state."""

from dataclasses import dataclass
from math import dist, isfinite

from convert.Geometry.Extrude.Polygon.PolygonExtrude import BuildPrism
from convert.Geometry.Extrude.Polygon.PrismRing import MeasureRing
from convert.Geometry.Parasolid import DecodePartData
from convert.adapters.solidworks.Archive.Partition.CheckXmtAttrs import CheckXmtAttrs
from convert.adapters.solidworks.Archive.Partition.History.ReadXmtStages import ReadXmtStages
from convert.adapters.solidworks.Archive.Partition.ReadActiveNodes import ReadActiveNodes
from convert.adapters.solidworks.Assembly.PlanarMates.GraphValue import ReadNodeName
from convert.adapters.solidworks.Container.Format import KPartitionStream
from convert.adapters.solidworks.Core.TypedResolved.BodyNames.ReadBodyFaces import ReadBodyFaces
from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.Lines.ReadLineLoop import ReadLineLoop
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from interchange.geometry.Models.GeometryCurves import LineGeometry
from interchange.geometry.Models.VectorPlane import PlaneVector
from para.Partition import frame_payloads, read_partition, write_payloads
from para.Tracking import FILETIME_TICKS_PER_SECOND, FILETIME_UNIX_EPOCH, local_downstream_face_words, unchanged_face_stamp
from para.prism.SdkPrismPartition import edge_key, pairs
from para.rectangle.Allocate import Mark, Marks, Ref
from para.rectangle.AttributeChains import Install, register_attributes
from para.rectangle.Geometry import FaceRole, topology_nodes
from para.rectangle.RectangleAttributes import face_payload
from para.rectangle.RectanglePartition import complete_topology, finish_prism_projection

BODY_ATTRS = {
    "ENT_TIME_STAMP_2001", "ATOM_ID_2001", "LAST_BODY_MODIFYING_FEATURE_ID", "SWIMPLICITBODYNAME_ID_U",
    "BODY_MATCH", "BODY_RECIPE_2001", "SDL/TYSA_COLOUR_2", "SDL/TYSA_TRANSLUCENCY_2", "BODY_IN_LIGHTWEIGHT_PERM",
}
FACE_ATTRS = {"FACE_ID_2001", "DOWNSTREAM_FACE_ID", "SWEntUnchanged"}


@dataclass(frozen=True)
class SavedFaceTrack:
    cap: bool
    member: int
    process_id: int
    kernel_tag: int


@dataclass(frozen=True)
class SavedPartitionState:
    feature_id: int
    atom_id: int
    body_match: int
    body_stamp: int
    name: str
    creation_second: int
    face_stamp: int
    update_second: int
    update_fraction: int
    colour: tuple[float, float, float]
    transparency: float
    marks: Marks
    faces: tuple[SavedFaceTrack, ...]
    profile_words: tuple
    depth_word: str


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def graph_owners(link):
    profile, boss = link.ResolvedValue.RootsValue[-2:]
    features = IndexFeatures(link)
    owner = ReadExtrude(link, boss, features)
    root = link.ConfigValue.RootValue
    feature_id = NativeNodeId(boss)
    manager = root.FieldsValue["fd88"]
    atoms = manager["atoms"]
    require(len(atoms) == 1, "saved prism requires a sole configured atom")
    atom = atoms[0]["o"]
    fields = atom.FieldsValue
    atom_id = fields["f140"]
    require(owner.ProfileValue is profile and boss.FieldsValue["f528"] == {"n": 1, "items": [{"o": atom}]}
            and boss.FieldsValue["f498"] == [{"v": atom_id}]
            and (fields["f12c"], fields["f130"], fields["body_kind"]) == (feature_id, feature_id, 0)
            and fields["f180"] == fields["f1b0"] and fields["f180"] > 0,
            "saved prism body does not belong to the configured blind Boss")
    frame = ReadPrismFrame(profile, root, features, FrontOnly=True)
    loop = ReadLineLoop(profile.FieldsValue["pd_f80"], link)
    depth = owner.DepthValue.Parameter.FieldsValue["f58"]
    source_pairs = []
    profile_words = []
    for index in loop.OrderValue:
        line = loop.LinesValue[index]
        points = tuple(loop.PointsValue[key] for key in (line.StartValue, line.EndValue))
        start, end = (PlaneVector(*point.PositionValue) for point in points)
        profile_words.append((line.PermanentId, *(point.FieldsValue["pos"][key].hex()
                                                  for point in points for key in ("x", "y"))))
        source_pairs.append((line.PermanentId, LineGeometry(start, end)))
    result, volume, area, _ = BuildPrism("SavedBoss", frame, tuple(edge for _, edge in source_pairs), 0.0, depth * 1000)
    source_ids = {edge_key(edge.start, edge.end): key for key, edge in source_pairs}
    require(len(source_ids) == len(set(source_ids.values())) == len(source_pairs),
            "saved prism requires distinct actual sketch line owners")
    ordered, _, _ = MeasureRing(tuple(edge.start for _, edge in source_pairs))
    start, end, *sides = result.faces
    roles = {start.id: (True, 0), end.id: (True, 1)}
    roles.update((face.id, (False, source_ids[edge_key(first, second)]))
                 for face, (first, second) in zip(sides, pairs(ordered), strict=True))
    expected_marks = (boss.FieldsValue["f3d0"].FieldsValue["f18"], root.FieldsValue["fe38"].FieldsValue["f18"])
    return (result, roles, volume, area, feature_id, atom_id, fields["f180"], ReadNodeName(boss), expected_marks,
            tuple(profile_words), depth.hex())


def typed_attributes(nodes, owner, names):
    fields = {}
    seen = set()
    key = owner.fields["attributes_features"]
    previous = 0
    while key:
        node = nodes[key]
        require(key not in seen and node.kind == 81 and node.fields["owner"] == owner.index
                and node.fields["previous"] == previous, "saved prism attribute chain is not reciprocal")
        seen.add(key)
        row = node.fields
        definition = nodes[row["definition"]]
        ident = nodes[definition.fields["identifier"]]
        name = ident.fields["string"]
        require(definition.kind == 80 and ident.kind == 79 and name in names - fields.keys(),
                "saved prism has an unknown or duplicate owned attribute")
        values = []
        for kind, index in zip(definition.fields["fields"], row["fields"], strict=True):
            entry = nodes[index] if index else None
            require(entry is None or entry.kind == {1: 82, 2: 83, 10: 98}.get(kind),
                    "saved prism has an unclassified attribute value")
            values.append(tuple(entry.fields["values"]) if entry else None)
        fields[name] = tuple(values)
        previous, key = key, row["next"]
    require(fields.keys() == names, "saved prism attribute roster is incomplete")
    return fields


def face_vertices(nodes, face):
    loop = nodes[face.fields["loop"]]
    require(loop.kind == 15 and loop.fields["face"] == face.index and not loop.fields["next"],
            "saved prism face requires one owned loop")
    start = loop.fields["halfedge"]
    index = start
    vertices = []
    seen = set()
    while index not in seen:
        seen.add(index)
        fin = nodes[index]
        other = nodes[fin.fields["other"]]
        following = nodes[fin.fields["forward"]]
        require(fin.kind == other.kind == following.kind == 17 and other.fields["other"] == index
                and fin.fields["loop"] == loop.index and other.fields["edge"] == fin.fields["edge"]
                and other.fields["sense"] != fin.fields["sense"] and following.fields["backward"] == index
                and fin.fields["vertex"] == nodes[following.fields["other"]].fields["vertex"],
                "saved prism face fin ownership is incoherent")
        vertex = nodes[fin.fields["vertex"]]
        point = nodes[vertex.fields["point"]]
        require(vertex.kind == 18 and point.kind == 29 and point.fields["owner"] == vertex.index,
                "saved prism vertex lost its point")
        vertices.append(tuple(point.fields["pvec"]))
        index = following.index
    require(index == start and len(vertices) >= 3, "saved prism face does not close")
    return vertices


def model_face_vertices(model):
    vertices = {row.id: tuple(value / 1000 for value in (row.point.x, row.point.y, row.point.z))
                for row in model.vertices}
    edges = {row.id: row for row in model.edges}
    uses = {row.id: row for row in model.coedges}
    loops = {row.id: row for row in model.loops}
    result = {}
    for face in model.faces:
        loop_id, = face.loop_ids
        result[face.id] = []
        for use_id in loops[loop_id].coedge_ids:
            use = uses[use_id]
            edge = edges[use.edge_id]
            result[face.id].append(vertices[edge.end_vertex_id if use.reversed else edge.start_vertex_id])
    return result


def capture_face_tracks(partition, model, roles, feature_id):
    nodes = {node.index: node for node in partition.nodes}
    geometries = model_face_vertices(model)
    found = {}
    stamps = set()
    epochs = set()
    times = set()
    for face in (node for node in nodes.values() if node.kind == 14):
        stored = face_vertices(nodes, face)
        matches = [key for key, positions in geometries.items() if len(positions) == len(stored)
                   and any(all(dist(a, b) <= 1e-12 for a, b in zip(positions, stored[i:] + stored[:i], strict=True))
                           for i in range(len(stored)))]
        require(len(matches) == 1 and matches[0] not in found, "saved face does not own one actual prism boundary")
        key, = matches
        data = typed_attributes(nodes, face, FACE_ATTRS)
        _, _, reference, allocation = data["FACE_ID_2001"]
        cap, member = roles[key]
        epoch = reference[2]
        process, trailing = allocation
        require(data["FACE_ID_2001"] == face_payload(FaceRole(cap, member), feature_id, epoch, process)
                and trailing == 0, "saved face does not identify its actual sketch line or end cap")
        (stamp_tuple,) = data["SWEntUnchanged"]
        stamp, = stamp_tuple
        tag, low = divmod(stamp & 0xFFFFFFFF, 1 << 16)
        downstream, a, b = data["DOWNSTREAM_FACE_ID"]
        require(a is b is None and len(downstream) == 6, "saved prism has nonlocal downstream identity")
        ticks = ((downstream[2] & 0xFFFFFFFF) << 32) | (downstream[1] & 0xFFFFFFFF)
        second, fraction = divmod(ticks - FILETIME_UNIX_EPOCH, FILETIME_TICKS_PER_SECOND)
        require(local_downstream_face_words(second, fraction) == downstream,
                "saved face downstream time does not match local format")
        require(tag > 0 and process > 0, "saved prism face requires a positive tracking identity")
        stamps.add(low)
        epochs.add(epoch)
        times.add((second, fraction))
        found[key] = SavedFaceTrack(cap, member, process, tag)
    require(len(found) == len(roles) == len({row.kernel_tag for row in found.values()})
            == len({row.process_id for row in found.values()})
            and len(epochs) == len(times) == len(stamps) == 1, "saved prism face identity or tracking is incomplete")
    return tuple(found[key] for key in roles), next(iter(epochs)), next(iter(stamps)), next(iter(times))


def saved_marks(partition, expected_marks):
    require(len(partition.history) == 3, "saved prism needs exactly three retained marks")
    final, initial, activation = partition.history
    require((final.mark.fields["id"], activation.mark.fields["id"]) == expected_marks
            and initial.mark.fields["id"] == 1 and initial.mark.fields["delta_key"] == 0
            and final.rollback is not None and initial.rollback is None and activation.rollback is not None
            and not activation.rollback.deleted and not final.rollback.previous_world.fields["body"]
            and not activation.rollback.previous_world.fields["body"],
            "saved prism does not roll back to the actual warm activation and empty initial state")
    return Marks(*(Mark(name, row.mark.fields["id"], row.mark.fields["delta_key"]) for name, row in
                   (("initial", initial), ("activation", activation), ("geometry", final))))


def capture_saved_partition(payload, link):
    model, roles, _, _, feature_id, atom_id, matching, title, mark_ids, profile_words, depth_word = graph_owners(link)
    packet = read_partition(payload)
    nodes = {node.index: node for node in packet.nodes}
    world = nodes[1]
    body = nodes[world.fields["body"]]
    require(world.kind == 101 and body.kind == 12 and body.fields["owner"] == 1
            and sum(node.kind == 12 for node in nodes.values()) == 1, "saved prism has no single active world solid")
    validate_kernel(payload, mark_ids, len(roles), body.index)
    data = typed_attributes(nodes, body, BODY_ATTRS)
    name = unicode_words(title)
    body_stamp = link.ConfigValue.HeaderValue.FieldsValue["f44"]
    constants = {
        "BODY_MATCH": ((matching,),), "ATOM_ID_2001": (None, (atom_id,)),
        "LAST_BODY_MODIFYING_FEATURE_ID": (None, (feature_id,)), "SWIMPLICITBODYNAME_ID_U": (name, None),
        "BODY_RECIPE_2001": (None, None), "ENT_TIME_STAMP_2001": (None, (body_stamp,)),
        "BODY_IN_LIGHTWEIGHT_PERM": (None, (1,)),
    }
    require(all(data[key] == value for key, value in constants.items()), "saved world body has a foreign owner or stamp")
    colour, = data["SDL/TYSA_COLOUR_2"]
    (transparency,), = data["SDL/TYSA_TRANSLUCENCY_2"]
    require(len(colour) == 3 and all(isfinite(x) and 0 <= x <= 1 for x in (*colour, transparency)),
            "saved prism appearance is outside ordinary RGB and translucency")
    faces, epoch, face_stamp, (second, fraction) = capture_face_tracks(packet, model, roles, feature_id)
    return SavedPartitionState(feature_id, atom_id, matching, body_stamp, title, epoch, face_stamp, second, fraction,
                               colour, transparency, saved_marks(packet, mark_ids), faces, profile_words, depth_word)


def generate_saved_partition(link, state):
    model, roles, volume, area, feature_id, atom_id, body_match, title, mark_ids, profile_words, depth_word = graph_owners(link)
    require(type(state) is SavedPartitionState and (state.feature_id, state.atom_id, state.body_match, state.name)
            == (feature_id, atom_id, body_match, title)
            and state.body_stamp == link.ConfigValue.HeaderValue.FieldsValue["f44"]
            and (state.marks.selected.mark_id, state.marks.activation.mark_id) == mark_ids,
            "saved partition intent does not belong to the actual Boss, configured atom or history")
    require((state.profile_words, state.depth_word) == (profile_words, depth_word),
            "saved partition tracking does not match the unchanged profile and driving depth")
    tracks = {(row.cap, row.member): row for row in state.faces}
    require(len(tracks) == len(state.faces) == len(roles) and tracks.keys() == set(roles.values())
            and len({row.kernel_tag for row in state.faces}) == len(state.faces)
            and len({row.process_id for row in state.faces}) == len(state.faces)
            and all(type(row.kernel_tag) is int and 0 < row.kernel_tag <= 0xFFFF for row in state.faces),
            "saved partition intent lost a cap or actual sketch line")
    body = Ref(model.bodies[0].id)
    events = []
    for key, role in roles.items():
        record = tracks[role]
        events.extend((
            Install(Ref(key), "DOWNSTREAM_FACE_ID",
                    (local_downstream_face_words(state.update_second, state.update_fraction), None, None)),
            Install(Ref(key), "FACE_ID_2001",
                    face_payload(FaceRole(*role), feature_id, state.creation_second, record.process_id)),
            Install(Ref(key), "SWEntUnchanged", ((unchanged_face_stamp(record.kernel_tag, state.face_stamp),),)),
        ))
    names = unicode_words(title)
    events.extend(Install(body, key, values) for key, values in (
        ("ENT_TIME_STAMP_2001", (None, (state.body_stamp,))), ("ATOM_ID_2001", (None, (atom_id,))),
        ("LAST_BODY_MODIFYING_FEATURE_ID", (None, (feature_id,))), ("SWIMPLICITBODYNAME_ID_U", (names, None)),
        ("BODY_MATCH", ((body_match,),)), ("BODY_RECIPE_2001", (None, None)),
        ("SDL/TYSA_COLOUR_2", (state.colour,)), ("SDL/TYSA_TRANSLUCENCY_2", ((state.transparency,),)),
        ("BODY_IN_LIGHTWEIGHT_PERM", (None, (1,))),
    ))
    topology, next_id = complete_topology(topology_nodes(model, state.marks))
    active, transient, next_id = register_attributes(topology, body, tuple(events), next_id)
    generated = finish_prism_projection(active, next_id, state.marks, transient).partition
    return frame_payloads(write_payloads(generated)), volume, area


def validate_kernel(payload, marks, face_count, body_id):
    active, delta = DecodePartData(payload, KPartitionStream)
    require((active.kind, delta.kind) == ("partition", "deltas"), "saved prism requires active then rollback payloads")
    nodes = ReadActiveNodes(active.data)
    body = nodes[body_id]
    ReadBodyFaces(nodes, body, face_count)
    CheckXmtAttrs(nodes, body)
    stages = ReadXmtStages(delta.data, nodes, tuple(reversed(marks)))
    require(tuple(stage.MarkValue.Integer("id") for stage in stages) == (*marks, 1)
            and all(stage.NodesValue[1].Integer("body") == 0 for stage in stages[1:]),
            "saved prism rollback does not restore its empty activation and initial states")
    return stages, nodes


def unicode_words(title):
    encoded = title.encode("utf-16-le")
    return tuple(int.from_bytes(encoded[index:index + 2], "little") for index in range(0, len(encoded), 2))
