"""Verify the annular d5c0 chain records against typed discovery and control files."""

import argparse
import json
from pathlib import Path
from struct import pack_into

from VerifyRadialValues import CORRELATION, DISCOVERY_MODEL, reject
from VerifySketchGeometry import RESOLVED, SOURCE, START, digest, inspect_geometry, require
from ContourChains import PROFILE_CLASS, write_annular_contour_chains, write_circular_chain
from PartArchive import PartArchiveWriter
from RectangleSupport import KChainClass, KChainFields
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Format import KResolvedFeaturesStream

DISCLOSURE = "f3c0a51087ced0046c709ea6b37c720555c8ef554151fdfcce7faea86b91d1bd"
D19_START = 10525
D19_END = 10688
D19_PROFILE_OBJECT = 183
D19_MAP_NEXT = 214
CONTROLS = {
    "ControlCircle": (
        "ee3d82b60adef1a7688fd0e6086d797f8c956c41e070670a581ad8669c9c35b7",
        "2a71d72e52aab50efe54fa41a5a92e6eb7461e57bd81ee3c5d454fe53735b366",
        8616, 8711, 1, (0,),
    ),
    "D20TwoCircles": (
        "ad42689b2b3e6e586b7acaff4c7f1c83e1839864c0877295fdd80a424aa92144",
        "cd0bb17e88b55f7a4e5ffa4da05746b22190530d520d9c41f5548183741a7122",
        10722, 10885, 216, (1, 0),
    ),
}


def resolved_from(path, source_pin, stream_pin):
    source = path.read_bytes()
    require(digest(source) == source_pin, "source archive SHA-256 differs")
    resolved = SldprtArchive.from_bytes(source).require(KResolvedFeaturesStream)
    require(digest(resolved) == stream_pin, "resolved stream SHA-256 differs")
    return resolved


def inspect(blob, start, map_next, local_members, order, existing_class=None):
    classes = {} if existing_class is None else {existing_class: KChainClass}
    cursor = ArchiveCursor(blob, start, map_next, classes, {})
    require(cursor.ReadInts("<Ii") == (len(order), len(order)), "d5c0 count does not bind both ordered contour collections")
    rows = []
    for position, arc_slot in enumerate(order):
        begin = cursor.Offset
        kind = KClassRefKind if position or existing_class is not None else KDefinitionKind
        _, _, object_slot = cursor.TakePointer((KChainClass,), kind, CompactOnly=True)
        member_offset = cursor.Offset + 2 - start
        count, member, secondary_count, secondary_slot, *chain_fields = cursor.ReadInts("<HIHI6i")
        require((count, secondary_count) == (1, 1) and tuple(chain_fields) == KChainFields,
                "expected ordinary single-member contour state")
        require((secondary_slot, member) == (arc_slot, local_members[arc_slot]),
                "contour row does not target its actual ordered circular member")
        require(cursor.ReadText() == "" and cursor.ReadInts("<H2I") == (0, 0xFFFFFFFF, 0),
                "expected no auxiliary contour handles or map")
        cursor.ReadNull()
        cursor.ReadNull()
        require(cursor.ReadInts("<3i") == (0, 0, 0), "unexpected modern contour trailer")
        rows.append({"span": [begin, cursor.Offset], "member": member, "arc_slot": arc_slot,
                     "object": object_slot, "member_offset": member_offset})
    return {"end": cursor.Offset, "next_index": cursor.NextIndex, "chains": rows}


def generate(model, *, map_next=D19_MAP_NEXT, profile_slot=D19_PROFILE_OBJECT, existing_class=None):
    writer = PartArchiveWriter()
    writer.SetNextIndex(map_next)
    writer.objects[profile_slot] = PROFILE_CLASS
    if existing_class is not None:
        writer.classes[KChainClass] = existing_class
    profile = ArchiveNode(RuntimeClass(PROFILE_CLASS, 1), {"pd_f80": model})
    write_annular_contour_chains(writer, KConfigGen, profile, profile_slot, model, tuple(reversed(model.arcs)))
    output = writer.build()
    readback = inspect(output, 0, map_next, (1, 2), (1, 0), existing_class)
    require(readback["end"] == len(output) and readback["next_index"] == writer.next_index,
            "generated chains did not stop at their complete typed boundary")
    return output, readback


def verify_controls(paths, ledger):
    observations = {}
    for name, path in paths.items():
        source_pin, stream_pin, start, end, map_next, order = CONTROLS[name]
        source = resolved_from(path, source_pin, stream_pin)
        case = ledger[name]
        arcs = case["segments"]
        require(all(arc["is_full_circle_by_index_identity"] for arc in arcs)
                and len({arc["point_indices"]["center"] for arc in arcs}) == len(order),
                f"{name} must be the independent full-circle control")
        members = tuple(arc["fields"]["f08"] for arc in arcs)
        reader = inspect(source, start, map_next, members, order)
        writer = PartArchiveWriter()
        writer.SetNextIndex(map_next)
        writer.raw(len(order).to_bytes(4, "little") * 2)
        for slot in order:
            write_circular_chain(writer, slot, members[slot])
        require(reader["end"] == end and writer.build() == source[start:end],
                f"{name} does not match the ordinary circular record encoding")
        observations[name] = {"span": [start, end], "sha256": digest(writer.build()),
                              "members": [members[slot] for slot in order], "arc_slots": list(order)}
    return observations


def verify(d19, circle, disjoint, disclosure, correlation):
    source = resolved_from(d19, SOURCE, RESOLVED)
    typed = disclosure.read_bytes()
    require(digest(typed) == DISCLOSURE, "unexpected independent D19 typed disclosure")
    profile = json.loads(typed)["profile"]
    require(profile["feature"]["object"] == D19_PROFILE_OBJECT
            and profile["feature"]["span"][0] < START < D19_START < D19_END < profile["feature"]["span"][1],
            "D19 typed location no longer stays inside the actual profile owner")
    ledger_bytes = correlation.read_bytes()
    require(digest(ledger_bytes) == CORRELATION, "unexpected #121 field-correlation ledger")
    ledger = {case["name"]: case for case in json.loads(ledger_bytes)["case_ledger"]}
    arcs = inspect_geometry(source, START)["arcs"]
    outer, inner = arcs
    require(outer["center_slot"] == inner["center_slot"] and 0 < inner["radius_m"] < outer["radius_m"],
            "D19 does not form an actual concentric annular contour")
    observed = inspect(source, D19_START, D19_MAP_NEXT, tuple(arc["id"] for arc in arcs), (1, 0))
    require([{k: row[k] for k in ("span", "arc_slot", "member", "object")} for row in observed["chains"]] == profile["chains"],
            "chain records differ from the independently typed profile owner graph")
    output, generated = generate(DISCOVERY_MODEL)
    require(observed["end"] == D19_END and output == source[D19_START:D19_END],
            "generated annular contour differs from its complete native d5c0 range")

    translated = AnnularGeometry((-0.013175, 0.0089375), 0.016375, 0.009125)
    geometry_only, _ = generate(translated)
    relocated, relocated_proof = generate(translated, map_next=420, profile_slot=385, existing_class=380)
    require(geometry_only == output and [row["object"] for row in relocated_proof["chains"]] == [420, 421],
            "coordinate/radius edits or a new map changed the contour's membership")

    wrong = bytearray(output)
    pack_into("<I", wrong, generated["chains"][0]["member_offset"], 1)
    reject(lambda: inspect(wrong, 0, D19_MAP_NEXT, (1, 2), (1, 0)), "actual ordered circular member")
    wrong = bytearray(output)
    for row in generated["chains"]:
        pack_into("<IHI", wrong, row["member_offset"], 3 - row["member"], 1, 1 - row["arc_slot"])
    reject(lambda: inspect(wrong, 0, D19_MAP_NEXT, (1, 2), (1, 0)), "actual ordered circular member")

    writer = PartArchiveWriter()
    writer.SetNextIndex(D19_MAP_NEXT)
    writer.objects[D19_PROFILE_OBJECT] = PROFILE_CLASS
    owner = ArchiveNode(RuntimeClass(PROFILE_CLASS, 1), {"pd_f80": DISCOVERY_MODEL})
    detached = ArchiveNode(RuntimeClass(PROFILE_CLASS, 1), {"pd_f80": translated})
    outer, inner = DISCOVERY_MODEL.arcs
    for profile_node, profile_slot, order, reason in (
        (owner, D19_PROFILE_OBJECT, (outer, inner), "actual inner and outer"),
        (owner, D19_PROFILE_OBJECT, (translated.arcs[1], outer), "actual inner and outer"),
        (detached, D19_PROFILE_OBJECT, (inner, outer), "allocated profile and its actual sketch"),
        (owner, D19_PROFILE_OBJECT + 1, (inner, outer), "allocated profile and its actual sketch"),
    ):
        reject(lambda: write_annular_contour_chains(writer, KConfigGen, profile_node, profile_slot,
                                                   DISCOVERY_MODEL, order), reason)
    require(not writer.build() and writer.next_index == D19_MAP_NEXT, "invalid contour mutated archive state")
    return {
        "scope": "annular-profile-d5c0-only", "source_sha256": SOURCE, "resolved_sha256": RESOLVED,
        "source_span": [D19_START, D19_END], "bytes": len(output), "sha256": digest(output),
        "chains": observed["chains"], "independent_typed_owner_sha256": DISCLOSURE,
        "control_correlation_sha256": CORRELATION,
        "controls": verify_controls({"ControlCircle": circle, "D20TwoCircles": disjoint}, ledger),
        "relocated_sha256": digest(relocated),
        "refused": ["wrong_member", "reordered_wire", "reordered_model", "foreign_arc", "detached_profile", "unallocated_profile_slot"],
        "full_native_part_generated": False, "native_application_observations": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "circle", "disjoint", "disclosure", "correlation"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.source, args.circle, args.disjoint, args.disclosure, args.correlation)
    print(json.dumps(result, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
