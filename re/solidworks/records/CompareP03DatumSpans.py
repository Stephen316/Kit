"""Classify the exact P03 datum and Origin deltas without rewriting archives."""

from argparse import ArgumentParser
from base64 import b64decode
from dataclasses import dataclass, fields, replace
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "re/solidworks/WriterResearch")]

from OrdinaryResolved import BeginOrdinaryResolved, ReadResolvedSystem, ResolvedSystem
from PartArchive import PartArchiveState
from convert.adapters.solidworks.Config.OrdinaryMap import ReadOrdinaryMap
from convert.adapters.solidworks.Container.Archive import ContainerMo, ReadTag
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Resolved.OriginProfile import ReadOrigin
from convert.adapters.solidworks.Resolved.ResolvedHead import OpenResolved
from convert.adapters.solidworks.Resolved.SystemPrefix import ReadSysPrefix

STREAM = "Contents/Config-0-ResolvedFeatures"


@dataclass
class Snapshot:
    data: bytes
    generation: int
    initial: PartArchiveState
    final: PartArchiveState
    system: ResolvedSystem
    ranges: dict
    geometry: dict
    references: dict


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(blob):
    return sha256(blob).hexdigest()


def checked_file(path, expected):
    blob = path.read_bytes()
    require(digest(blob) == expected, f"unexpected SHA-256 for {path.name}")
    return blob


def map_state(cursor):
    return PartArchiveState(
        cursor.NextIndex,
        tuple(sorted(cursor.Classes.items())),
        tuple(sorted(cursor.Objects.items())),
    )


def regenerate(snapshot, system):
    writer, _ = BeginOrdinaryResolved(snapshot.generation, snapshot.initial, system)
    require(writer.Snapshot() == snapshot.final, "generated class and object map")
    assembled = writer.build()
    require(len(assembled) == snapshot.ranges["Origin"][1], "generated return offset")
    return assembled


def read_snapshot(blob):
    archive = SldprtArchive.from_bytes(blob)
    generation = ContainerMo(archive.streams)
    config, model = ReadOrdinaryMap(archive.require("Contents/Config-0"), generation)
    stream = archive.require(STREAM)
    reader = OpenResolved(stream, config, 18 + model["atom_count"])
    initial = map_state(reader)
    packaged = initial.Cursor(stream, reader.Offset)
    prefix = ReadSysPrefix(packaged)
    origin = ReadOrigin(packaged, generation)
    reader.PointerEvents = []
    system = ReadResolvedSystem(reader, generation)
    final = map_state(reader)
    require(
        reader.Offset == packaged.Offset and final == map_state(packaged),
        "platform and research walks must share the exact return and allocation map",
    )
    ranges = {row.NameValue: (row.Offset, row.EndOffset) for row in prefix.Planes}
    ranges[origin.NameValue] = (origin.Offset, origin.EndOffset)
    geometry = {
        row.NameValue: {
            "origin_metres": row.Geometry.PointMetres,
            "normal": row.Geometry.NormalWorld,
            "basis": row.Geometry.BasisValue,
            "shift_scale": row.Geometry.ShiftScale,
        }
        for row in prefix.Planes
    }
    geometry[origin.NameValue] = {
        "point_metres": origin.Geometry.PointValue,
        "relation_type": origin.Geometry.RelationType,
        "support_feature_id": origin.Support.FeatureId,
        "support_feature_span": (origin.Support.FeatureOffset, 4),
        "shift_scale": origin.Support.ShiftScale,
    }
    references = {
        offset: (kind, name, ReadTag(stream, offset))
        for offset, _, kind, name, _ in reader.PointerEvents
        if ranges["Front Plane"][0] <= offset < reader.Offset
    }
    result = Snapshot(
        stream, generation, initial, final, system, ranges, geometry, references
    )
    require(
        regenerate(result, system) == stream[: reader.Offset],
        "exact system prefix replay",
    )
    return result


def byte_deltas(left, right, span):
    start, end = span
    return [offset for offset in range(start, end) if left[offset] != right[offset]]


def map_field_delta(source, candidate, name, path, patched, observed):
    rebuilt = regenerate(candidate, patched)
    positions = byte_deltas(candidate.data, rebuilt, (0, len(rebuilt)))
    require(
        positions and set(positions) <= observed,
        f"one field owns only observed bytes: {name} {path}",
    )
    require(
        all(rebuilt[i] == source.data[i] for i in positions),
        f"source byte values for {name} {path}",
    )
    return positions


def inherited_changes(source, candidate, name, left, right, bind, observed):
    changes = {}
    for field in fields(left):
        first, second = getattr(left, field.name), getattr(right, field.name)
        if first == second:
            continue
        path = f"Feature.{field.name}"
        patched = bind(replace(right, **{field.name: first}))
        changes[path] = map_field_delta(
            source, candidate, name, path, patched, observed
        )
    return changes


def datum_changes(source, candidate, name, observed):
    if name == "Origin":
        left, right = source.system.Origin, candidate.system.Origin
        bind = lambda feature: replace(
            candidate.system, Origin=replace(right, Feature=feature)
        )
        changes = inherited_changes(
            source, candidate, name, left.Feature, right.Feature, bind, observed
        )
        for field in fields(left):
            if field.name == "Feature" or getattr(left, field.name) == getattr(
                right, field.name
            ):
                continue
            first = getattr(left, field.name)
            patched = replace(
                candidate.system, Origin=replace(right, **{field.name: first})
            )
            changes[field.name] = map_field_delta(
                source, candidate, name, field.name, patched, observed
            )
        return changes
    index = tuple(candidate.ranges).index(name)
    left, right = source.system.Planes[index], candidate.system.Planes[index]
    require(
        (left.Name, left.TreeId, left.View) == (right.Name, right.TreeId, right.View),
        f"shared datum and derived view {name}",
    )
    bind = lambda feature: replace(
        candidate.system,
        Planes=tuple(
            replace(row, Feature=feature) if number == index else row
            for number, row in enumerate(candidate.system.Planes)
        ),
    )
    return inherited_changes(
        source, candidate, name, left.Feature, right.Feature, bind, observed
    )


def reference_changes(source, candidate, span, unexplained):
    results = []
    for offset, (kind, owner, tag) in candidate.references.items():
        if not span[0] <= offset < span[1] or offset not in source.references:
            continue
        before_kind, before_owner, before = source.references[offset]
        if (kind, owner, tag.size) != (before_kind, before_owner, before.size):
            continue
        offsets = set(range(offset, offset + tag.size)) & unexplained
        if before.index != tag.index and offsets:
            results.append(
                {
                    "offset": offset,
                    "owner": owner,
                    "kind": kind,
                    "source_slot": before.index,
                    "candidate_slot": tag.index,
                    "changed_bytes": sorted(offsets),
                }
            )
    return results


def graph_retention(graph, snapshots):
    result = {}
    rows = {step["name"]: step for step in graph["feature_timeline"]["$tuple"]}
    for name in snapshots.ranges:
        row = rows[name]
        (span,) = (
            s
            for s in row["provenance"]["spans"]["$tuple"]
            if s["record_kind"] == "feature-record" and s["stream"] == STREAM
        )
        start, end = span["offset"], span["offset"] + span["length"]
        payload = b64decode(
            row["definition"]["object_data"]["record_data"]["$bytes"], validate=True
        )
        require(
            payload == snapshots.data[start:end], f"retained legacy bytes for {name}"
        )
        true_start, true_end = snapshots.ranges[name]
        result[name] = {
            "legacy_span": [start, end],
            "legacy_sha256": digest(payload),
            "omitted_prefix_bytes": start - true_start,
            "trailing_other_owner_bytes": end - true_end,
        }
    return result


def compare(source, candidate, source_graph, candidate_graph):
    require(source.ranges == candidate.ranges, "same typed datum boundaries")
    require(
        source.geometry == candidate.geometry, "same actual datum and Origin geometry"
    )
    report = {}
    source_legacy = graph_retention(source_graph, source)
    candidate_legacy = graph_retention(candidate_graph, candidate)
    for name, span in source.ranges.items():
        observed = set(byte_deltas(source.data, candidate.data, span))
        changes = datum_changes(source, candidate, name, observed)
        fields_found = {offset for offsets in changes.values() for offset in offsets}
        aliases = reference_changes(source, candidate, span, observed - fields_found)
        refs_found = {offset for row in aliases for offset in row["changed_bytes"]}
        legacy_deltas = byte_deltas(
            source.data, candidate.data, source_legacy[name]["legacy_span"]
        )
        report[name] = {
            "typed_span": span,
            "source_record_sha256": digest(source.data[slice(*span)]),
            "candidate_record_sha256": digest(candidate.data[slice(*span)]),
            "typed_field_changes": changes,
            "same_owner_reference_slot_changes": aliases,
            "unclassified_byte_offsets": sorted(observed - fields_found - refs_found),
            "changed_byte_count": len(observed),
            "legacy_changed_byte_offsets": legacy_deltas,
            "legacy_changed_bytes_outside_owner": sorted(set(legacy_deltas) - observed),
            "legacy_retention": {
                "source": source_legacy[name],
                "candidate": candidate_legacy[name],
            },
        }
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--handoff", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--control-receipt", type=Path, required=True)
    parser.add_argument("--control-receipt-sha256", required=True)
    args = parser.parse_args()
    manifest = json.loads(
        checked_file(args.handoff / "Manifest.json", args.manifest_sha256)
    )
    stock, candidate = [
        read_snapshot(checked_file(path, manifest["specimens"][name]))
        for path, name in (
            (args.source, "P03-solidworks-baseline-a.SLDPRT"),
            (args.candidate, "SourceOrder.SLDPRT"),
        )
    ]
    source_graph, candidate_graph = [
        json.loads(checked_file(args.handoff / filename, manifest["files"][filename]))
        for filename in ("SourceDesign.json", "CandidateDesign.json")
    ]
    receipt = json.loads(
        checked_file(args.control_receipt, args.control_receipt_sha256)
    )
    measurement_bytes = checked_file(
        args.control_receipt.parent / receipt["measurements"],
        receipt["measurement_receipt_sha256"],
    )
    measurements = json.loads(measurement_bytes)["observations"]["reopened_files"]
    controls = []
    for row in receipt["native_files"]:
        snapshot = read_snapshot(
            checked_file(args.control_receipt.parent / row["file"], row["sha256"])
        )
        require(
            snapshot.geometry == stock.geometry,
            "fixed source datum geometry across control shapes",
        )
        observed = measurements[row["file"]]
        controls.append(
            {
                "file": row["file"],
                "input_sha256": row["sha256"],
                "stream_sha256": digest(snapshot.data),
                "typed_prefix_end": snapshot.ranges["Origin"][1],
                "body_count": observed["body_count"],
                "volume_mm3": observed["volume_mm3"],
                "centroid_mm": observed["center_of_mass_mm"],
                "origin_profile_state": snapshot.system.Origin.ProfileState,
            }
        )
    report = compare(stock, candidate, source_graph, candidate_graph)
    print(
        json.dumps(
            {
                "scope": "offline_p03_datum_ownership",
                "sdk_revision": manifest["sdk_revision"],
                "stream": STREAM,
                "handoff_manifest_sha256": args.manifest_sha256,
                "control_receipt_sha256": args.control_receipt_sha256,
                "stream_sha256": {
                    "source": digest(stock.data),
                    "candidate": digest(candidate.data),
                },
                "geometry": stock.geometry,
                "records": report,
                "controls": controls,
                "map_counts": {
                    "source": [stock.initial.NextIndex, stock.final.NextIndex],
                    "candidate": [
                        candidate.initial.NextIndex,
                        candidate.final.NextIndex,
                    ],
                },
                "unresolved_semantics": {
                    "Origin.ProfileState": {
                        "source": stock.system.Origin.ProfileState,
                        "candidate": candidate.system.Origin.ProfileState,
                        "status": "numeric_field_owner_only",
                    }
                },
            },
            sort_keys=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
