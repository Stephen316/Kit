"""Rebuild ordinary saved unit records against disclosed Config-0 controls."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "AnnularBoss")]
from InspectRegionOwners121 import pinned_reader

SOURCES = {
    "discovery": "c979ed48249f02a254578bc31ab04365fca5bc61264325af7673406f0b12f246",
    "depth": "49b9afe5366d6af21dd848f7bcb68cb81d01a6f7f2b2a1dc404778c66db3467e",
    "two_tables": "fa1b84b7cd9e8860d549c599fdb536c6de965e3ec7b4ed5f53706cb57c743d33",
}


def digest(blob):
    return sha256(blob).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def map_signature(snapshot):
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode

    return [(entry.IndexValue, entry.EntryValue.ClassValue if type(entry.EntryValue) is ArchiveNode else entry.EntryValue)
            for entry in snapshot.EntriesValue]


def packet(config, source_owner):
    from convert.adapters.solidworks.Archive.Maps.MapSnapshot import MapSnapshot

    entries = config.MapValue.EntriesValue
    descriptor, = (entry for entry in entries if entry.EntryValue == source_owner.ClassValue)
    require(descriptor.IndexValue < source_owner.IndexValue, "table class must precede its root")
    start = source_owner.IndexValue - int(descriptor.IndexValue == source_owner.IndexValue - 1)
    return MapSnapshot(start, tuple(entry for entry in entries if entry.IndexValue < start))


def verify_case(kind, path):
    from SavedUnitState import capture_saved_unit_state, capture_table, install_saved_unit_owners, write_unit_owner
    from convert.adapters.solidworks.Archive.Config.Units.ReadUnitTable import ReadUnitTable
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Container.Archive import EncodeNull
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    data = path.read_bytes()
    require(digest(data) == SOURCES[kind], f"{kind} disclosure digest differs")
    archive = SldprtArchive.from_bytes(data)
    config = ReadNativeLink(archive, 0).ConfigValue
    physical = archive.require("Contents/Config-0")
    state = capture_saved_unit_state(config)
    root = ArchiveNode(config.RootValue.ClassValue, {})
    install_saved_unit_owners(root, state)
    report = {}
    for field, values in (("f9b8", state.document), ("f9c0", state.analysis)):
        source_owner = config.RootValue.FieldsValue[field]
        owner = root.FieldsValue[field]
        if source_owner is None:
            require(owner is None, "absent analysis units acquired an owner")
            seed = packet(config, config.RootValue.FieldsValue["f9b8"])
            payload, written_map = write_unit_owner(owner, seed)
            require(payload == EncodeNull() and written_map == seed, "null analysis pointer allocated an owner")
            report[field] = None
            continue
        require(owner is not source_owner, "construction reused a saved archive node")
        seed = packet(config, source_owner)
        payload, written_map = write_unit_owner(owner, seed)
        a, b = source_owner.StartOffset, source_owner.EndOffset
        require(payload == physical[a:b], f"{kind} {field} typed owner bytes differ")
        readback = ReadUnitTable(payload, 19000, seed)
        owned = {entry.IndexValue: entry.EntryValue for entry in readback.MapValue.EntriesValue}
        require(capture_table(readback.RootValue, owned, set()) == values
                and written_map.CounterValue == readback.MapValue.CounterValue
                and map_signature(written_map) == map_signature(readback.MapValue),
                "readback changed fields or map allocation")
        report[field] = {"span": [a, b], "map": [seed.CounterValue, written_map.CounterValue],
                         "sha256": digest(payload)}
    return state, config, report


def adversaries(state, config):
    from SavedUnitState import capture_saved_unit_state, make_saved_unit_owners, write_unit_owner
    from convert.adapters.solidworks.Archive.Config.Units.ReadUnitTable import ReadUnitTable

    def reject(call, phrase):
        try:
            call()
        except ValueError as error:
            require(phrase in str(error), f"unexpected refusal: {error}")
        else:
            raise ValueError("invalid source unit settings admitted")

    document = state.document
    first, *rows = document.rows
    seed = packet(config, config.RootValue.FieldsValue["f9b8"])
    owner, _ = make_saved_unit_owners(state)
    baseline, _ = write_unit_owner(owner, seed)
    changed = replace(first, scalars=tuple((key, 3 if key == "f0c" else value) for key, value in first.scalars))
    without_override = replace(first, length_override=None)
    for row in (changed, without_override):
        actual, _ = make_saved_unit_owners(replace(state, document=replace(document, rows=(row, *rows))))
        payload, _ = write_unit_owner(actual, seed)
        length = ReadUnitTable(payload, 19000, seed).RootValue.FieldsValue["items"][0]["o"].FieldsValue
        require(payload != baseline and length["f0c"] == dict(row.scalars)["f0c"]
                and (length["fb8"] is None) == (row is without_override),
                "changed precision or override did not reach independent typed readback")
    wrong = replace(first, scalars=(*first.scalars, ("unclassified", 1)))
    reject(lambda: make_saved_unit_owners(replace(state, document=replace(document, rows=(wrong, *rows)))),
           "unclassified saved unit field")
    reject(lambda: make_saved_unit_owners(replace(state, analysis=document)), "distinct ordered sixteen-row tables")
    other, _ = make_saved_unit_owners(state)
    source_owner = config.RootValue.FieldsValue["f9b8"]
    config.RootValue.FieldsValue["f9b8"] = other
    try:
        reject(lambda: capture_saved_unit_state(config), "actual distinct moUnitsTable_c")
    finally:
        config.RootValue.FieldsValue["f9b8"] = source_owner
    reject(lambda: make_saved_unit_owners(replace(state, document=replace(document, rows=(first, first, *rows[1:])))),
           "distinct typed rows")


def verify_composition(reader, units):
    from SavedUnitState import capture_saved_unit_state, install_saved_unit_owners

    sys.path.insert(0, str(reader / "re/solidworks/EncoderBoundary"))
    from ExactSketchIntent import make_mm_view, validate_si_plan
    from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds
    from convert.adapters.solidworks.Archive.Construction.Part.CheckPartInput import CheckPartInput
    from convert.adapters.solidworks.Archive.Construction.Part.FinishBlindMut import FinishBlindMut
    from convert.adapters.solidworks.Archive.Construction.Part.MakePartBaseMut import MakePartBaseMut
    from convert.adapters.solidworks.Archive.Construction.Part.MakePartProfMut import MakePartProfMut
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.Preparation.BindPartIntent import BindPartIntent
    from convert.adapters.solidworks.Core.Preparation.MakePartRecipe import MakePartRecipe
    from convert.adapters.solidworks.Core.Preparation.PlanPartWrite import PlanPartWrite
    from convert.adapters.solidworks.Core.Preparation.RequirePartPath import RequirePartPath
    from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
    from convert.adapters.solidworks.Core.TypedResolved.Lines.ReadLineLoop import ReadLineLoop
    from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
    from interchange.document.Models.DocumentModel import CadDocument

    request = reader / "re/solidworks/measurements/2026/EncoderRoundTrip/Requests/ExactSketchWithPresentation.json"
    raw_request = request.read_bytes()
    document = CadDocument.from_dict(json.loads(raw_request)["document"])
    plan = validate_si_plan(document)
    mm = make_mm_view(document)
    PlanPartWrite(mm)
    epoch = 1785626030
    locator = RequirePartPath(r"C:\KitEncoderRoundTrip\reconstruction.SLDPRT", epoch)
    inputs = BindPartIntent(mm, plan, MakePartRecipe(plan, epoch), locator)
    CheckPartInput(mm, inputs, plan)

    def compose(state):
        allocator = PersistentIds()
        system = MakePartBaseMut(inputs, plan, allocator)
        if state is not None:
            install_saved_unit_owners(system.RootValue, state)
        profile = MakePartProfMut(system, inputs, plan, allocator)
        return FinishBlindMut(system, profile, inputs, plan, allocator)

    cold = compose(None)
    generated = compose(units)
    require(generated.BytesValue == compose(units).BytesValue and generated.BytesValue != cold.BytesValue,
            "saved unit configuration must deterministically change the generated part")
    graph = ReadNativeLink(SldprtArchive.from_bytes(generated.BytesValue), 0)
    require(capture_saved_unit_state(graph.ConfigValue) == units, "complete config changed saved unit state")
    nodes = IndexFeatures(graph)
    boss, = (ReadExtrude(graph, node, nodes) for node in nodes.values() if node.ClassValue.NameValue == "moExtrusion_c")
    ring = ReadLineLoop(boss.ProfileValue.FieldsValue["pd_f80"], graph)
    require(len(ring.OrderValue) == 4 and boss.DepthValue.Parameter.FieldsValue["f58"].hex() == plan.DepthValue.hex()
            and graph.ResolvedValue.MapBase == graph.ConfigValue.MapValue.CounterValue,
            "config unit allocation did not preserve the linked sketch and driving Boss")
    return {"package_sha256": digest(generated.BytesValue), "config_map": graph.ConfigValue.MapValue.CounterValue,
            "resolved_map": graph.ResolvedValue.MapValue.CounterValue,
            "input_sha256": digest(raw_request),
            "changed_streams": sorted(name for name, blob in generated.StreamsValue.items()
                                      if blob != cold.StreamsValue[name])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    for field in SOURCES:
        parser.add_argument("--" + field.replace("_", "-"), type=Path, required=True)
    args = parser.parse_args()
    revision = pinned_reader(args.reader)
    results = {kind: verify_case(kind, getattr(args, kind)) for kind in SOURCES}
    state, config, _ = results["discovery"]
    require(state.analysis is None and state == results["depth"][0] and results["two_tables"][0].analysis is not None,
            "expected stable saved units across depth and independently present analysis owner")
    adversaries(state, config)
    print(json.dumps({"reader": revision, "cases": {kind: row[2] for kind, row in results.items()},
                      "typed_mutations": 2, "refusals": 4,
                      "scoped_composition": verify_composition(args.reader.resolve(), state)}, sort_keys=True))


if __name__ == "__main__":
    main()
