"""Classify the frozen P03 Comments folder difference with generated controls."""

from argparse import ArgumentParser
from dataclasses import replace
from hashlib import sha256
from json import dumps
from pathlib import Path
from struct import unpack_from
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [
    str(ROOT / "re/automation"),
    str(ROOT / "re/solidworks/WriterResearch"),
]

from SemanticComparison import DOCUMENT_BYTES, bounded_json, pinned_bytes
from BossOwners import KSystemFolders
from CmgrInherited import ArchiveFeature
from PartArchive import PartArchiveState, PartArchiveWriter
from ResolvedFolders import ReadSysFolders, SystemFolder, WriteSysFolders
from convert.adapters.solidworks.Config.OrdinaryMap import ReadOrdinaryMap
from convert.adapters.solidworks.Container.Archive import ContainerMo, ReadTag
from convert.adapters.solidworks.Container.Cmgr import Stamp
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Resolved.ResolvedHead import OpenResolved
from convert.adapters.solidworks.Resolved.SystemPrefix import ReadSysPrefix
from interchange.document.Models.DocumentModel import CadDocument

STREAM = "Contents/Config-0-ResolvedFeatures"
GENERATION = 19000


def words_changed(left, right):
    return [
        index
        for index, (before, after) in enumerate(zip(left, right, strict=True))
        if before != after
    ]


def control_fields():
    state = PartArchiveState(3, ((1, "moNodeName_c"),), ((2, "moNodeName_c"),))
    value = ArchiveFeature(
        UpdateStamp=0x16273849,
        LastGeneration=19000,
        LastBuild=2026225,
        FileTime=Stamp(0x11223344, 0x55667788),
    )
    controls = tuple(
        SystemFolder(name, identity, value) for identity, name in KSystemFolders
    )

    def emit(feature):
        folders = (replace(controls[0], Feature=feature), *controls[1:])
        writer = PartArchiveWriter(state)
        WriteSysFolders(writer, GENERATION, folders)
        data = writer.build()
        cursor = state.Cursor(data, 0)
        if ReadSysFolders(cursor, GENERATION) != folders or cursor.Offset != len(data):
            raise ValueError("independently authored folder control did not round-trip")
        return data

    baseline = emit(value)
    alternatives = {
        "update_stamp": (value.UpdateStamp, replace(value, UpdateStamp=0xA1B2C3D4)),
        "filetime_high": (
            value.FileTime.high,
            replace(value, FileTime=Stamp(0xA1B2C3D4, value.FileTime.low)),
        ),
        "filetime_low": (
            value.FileTime.low,
            replace(value, FileTime=Stamp(value.FileTime.high, 0xA1B2C3D4)),
        ),
    }
    fields = {}
    for owner, (old_value, alternative) in alternatives.items():
        changed = emit(alternative)
        offsets = words_changed(baseline, changed)
        if len(offsets) != 4 or offsets != list(range(offsets[0], offsets[0] + 4)):
            raise ValueError(f"{owner} failed the independent four-byte contrast")
        offset = offsets[0]
        if unpack_from("<I", baseline, offset) != (old_value,) or unpack_from(
            "<I", changed, offset
        ) != (0xA1B2C3D4,):
            raise ValueError(f"{owner} contrast did not encode its declared values")
        fields[owner] = {
            "relative_offset": offset,
            "width": 4,
            "encoding": "u32le",
            "control_values": [old_value, 0xA1B2C3D4],
            "control_stream_sha256": sha256(changed).hexdigest(),
        }
    return sha256(baseline).hexdigest(), fields


def specimen(data, design):
    archive = SldprtArchive.from_bytes(data)
    if ContainerMo(archive.streams) != GENERATION:
        raise ValueError("expected the pinned generation-19000 ordinary part")
    config, model = ReadOrdinaryMap(archive.require("Contents/Config-0"), GENERATION)
    if model["atom_count"] != 1:
        raise ValueError("expected the ordinary P03 single-boss configuration")
    stream = archive.require(STREAM)
    cursor = OpenResolved(stream, config, 19)
    folders = ReadSysFolders(cursor, GENERATION)
    prefix = ReadSysPrefix(OpenResolved(stream, config, 19))
    comments, favorites = prefix.FirstFolders[:2]
    saved = folders[0]
    if (comments.NameValue, comments.FeatureId, saved.Name, saved.TreeId) != (
        "Comments",
        8,
        "Comments",
        8,
    ) or comments.EndOffset != favorites.Offset:
        raise ValueError(
            "Comments and Favorites layout differs from the observed owners"
        )
    document = CadDocument.from_json(design.decode("utf-8"))
    (feature,) = (
        row for row in document.feature_timeline if row.id == "sldprt:feature:8"
    )
    (span,) = (
        span
        for span in feature.provenance.spans
        if span.record_kind == "feature-record"
    )
    retained_end = span.offset + span.length
    retained = stream[span.offset : retained_end]
    comments_tag = ReadTag(stream, comments.Offset)
    favorites_tag = ReadTag(stream, favorites.Offset)
    if (
        span.stream != STREAM
        or span.offset != comments.Offset + comments_tag.size
        or retained_end != favorites.Offset + favorites_tag.size
        or not comments.Offset
        < span.offset
        < favorites.Offset
        < retained_end
        < favorites.EndOffset
        or retained != feature.definition.object_data["record_data"]
    ):
        raise ValueError("frozen SDK bytes do not match the retained archive span")
    record = stream[comments.Offset : comments.EndOffset]
    values = saved.Feature
    return (
        record,
        retained,
        {
            "archive_sha256": sha256(data).hexdigest(),
            "sdk_design_sha256": sha256(design).hexdigest(),
            "tree_id": comments.FeatureId,
            "physical_span": [comments.Offset, comments.EndOffset],
            "physical_sha256": sha256(record).hexdigest(),
            "retained_span": [span.offset, retained_end],
            "retained_sha256": sha256(retained).hexdigest(),
            "next_class_prefix": [favorites.Offset, retained_end],
            "values": {
                "update_stamp": values.UpdateStamp,
                "filetime_high": values.FileTime.high,
                "filetime_low": values.FileTime.low,
                "last_generation": values.LastGeneration,
                "last_build": values.LastBuild,
                "regen_time": values.RegenTime,
            },
        },
    )


def trace(source, candidate, source_design, candidate_design):
    base_control, fields = control_fields()
    before, retained_before, left = specimen(source, source_design)
    after, retained_after, right = specimen(candidate, candidate_design)
    start, end = left["physical_span"]
    if [start, end] != right["physical_span"]:
        raise ValueError("physical folder boundaries differ")
    if left["retained_span"] != right["retained_span"]:
        raise ValueError("public retained folder boundaries differ")
    changed = {start + offset for offset in words_changed(before, after)}
    retained_start = left["retained_span"][0]
    retained_changed = {
        retained_start + offset
        for offset in words_changed(retained_before, retained_after)
    }
    for name, field in fields.items():
        offset = field["relative_offset"]
        width = field["width"]
        values = [observation["values"][name] for observation in (left, right)]
        if [
            unpack_from("<I", record, offset)[0] for record in (before, after)
        ] != values:
            raise ValueError(f"{name} range disagrees with the decoded native owner")
        region = set(range(start + offset, start + offset + width))
        field["stream_span"] = [min(region), max(region) + 1]
        field["source_candidate_values"] = values
        field["changed_stream_offsets"] = sorted(changed & region)
        changed -= region
        retained_changed -= region
    return {
        "schema": "kit.research.solidworks.p03-default-comments.v1",
        "semantic_qualification": "unverified",
        "stream": STREAM,
        "source": left,
        "candidate": right,
        "baseline_control_sha256": base_control,
        "fields": fields,
        "unclassified_physical_changed_offsets": sorted(changed),
        "unclassified_retained_changed_offsets": sorted(retained_changed),
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--handoff", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    arguments = parser.parse_args()
    manifest = bounded_json(
        pinned_bytes(
            arguments.handoff / "Manifest.json", arguments.manifest_sha256, 65536
        )
    )
    files, specimens = manifest["files"], manifest["specimens"]
    report = trace(
        pinned_bytes(
            arguments.source,
            specimens["P03-solidworks-baseline-a.SLDPRT"],
            DOCUMENT_BYTES,
        ),
        pinned_bytes(
            arguments.candidate, specimens["SourceOrder.SLDPRT"], DOCUMENT_BYTES
        ),
        pinned_bytes(
            arguments.handoff / "SourceDesign.json",
            files["SourceDesign.json"],
            DOCUMENT_BYTES,
        ),
        pinned_bytes(
            arguments.handoff / "CandidateDesign.json",
            files["CandidateDesign.json"],
            DOCUMENT_BYTES,
        ),
    )
    report["design_manifest_sha256"] = arguments.manifest_sha256
    report["design_sdk_revision"] = manifest["sdk_revision"]
    print(dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
