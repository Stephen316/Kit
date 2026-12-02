"""Verify indexed revision actors against the frozen native edit and restore saves."""

from argparse import ArgumentParser
import json
from pathlib import Path
from struct import pack_into, unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from WriteSourceCoreHistory import (
    CORE_PROPERTIES,
    MODEL_HEADER,
    digest,
    generate,
    pinned,
    project,
)
from ReadSavedRevisionActors import ReadModelSaveHistory
from VerifySourceCoreHistory import run
from convert.adapters.solidworks.Container.Archive import ContainerMo, ReadTag
from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive


def require(condition, message):
    if not condition:
        raise ValueError(message)


def open_archive(row):
    physical = pinned(Path(row["path"]), row["sha256"], 64 * 1024 * 1024)
    archive = SldprtArchive.from_bytes(physical)
    header = archive.require(MODEL_HEADER)
    require(header == archive.require("Header2"), "duplicated ModelHeader differs")
    history = ReadModelSaveHistory(header, ContainerMo(archive.streams))
    return physical, archive, header, history


def verify_row(name, row, workspace):
    pin = row["archive"]
    data, archive, header, history = open_archive(pin)
    require(
        digest(header)
        == row["clear_header2_sha256"]
        == row["clear_config_header_sha256"],
        "physical ModelHeader custody differs",
    )
    source, evidence_path = workspace / (name + ".SLDPRT"), workspace / (name + ".json")
    source.write_bytes(data)
    evidence_bytes = run(
        "project", evidence_path, {"source": source, "source_sha256": pin["sha256"]}
    )
    saved = json.loads(evidence_bytes)["source_save"]
    xml = run(
        "generate",
        workspace / (name + ".xml"),
        {
            "evidence": evidence_path,
            "evidence_sha256": digest(evidence_bytes),
            "modified_by": saved["last_modified_by"],
            "modified_utc": saved["modified_utc"],
        },
    )
    require(
        xml == archive.require(CORE_PROPERTIES), "save core failed full reconstruction"
    )
    slot = history.ModifierSlot(saved["last_modified_by"])
    events = tuple(
        (log.TreeId, event)
        for log in history.Revisions
        for event in log.Events
        if event.UserSlot == slot
    )
    require(
        len(history.Users) == 2
        and slot == 1
        and len(events) == (2 if name.endswith("Restored") else 1)
        and len({owner for owner, _ in events}) == 1
        and all(
            event.Kind == 1 and event.Time <= history.Modified for _, event in events
        ),
        "saved modifier does not own the measured new revision events",
    )
    for owner in ("candidate_stage", "reopen_stage"):
        stage = row[owner]
        pinned(Path(stage["path"]), stage["sha256"], 4 * 1024 * 1024)
    return {
        "archive_sha256": pin["sha256"],
        "header_sha256": digest(header),
        "core_sha256": digest(xml),
        "projection_sha256": digest(evidence_bytes),
        "revision_log_count": len(history.Revisions),
        "user_count": len(history.Users),
        "core_modifier_slot": slot,
        "owned_modifications": [
            {
                "tree_id": owner,
                "span": event.Span,
                "seconds_before_save": history.Modified - event.Time,
            }
            for owner, event in events
        ],
    }, (data, archive, header, events[-1][1])


def verify_refusals(workspace, last):
    data, archive, model_header, event = last
    changed = bytearray(model_header)
    start, _ = event.Span
    subject = start + ReadTag(model_header, start).size + 2
    require(unpack_from("<H", changed, subject) == (1,), "contrast is the actor field")
    pack_into("<H", changed, subject, 2)
    mutated = BuildSldprt(
        {**archive.streams, MODEL_HEADER: bytes(changed), "Header2": bytes(changed)},
        Template=data,
    )
    evidence = project(data)
    foreign_core = generate(
        evidence, "Foreign research modifier", evidence["source_save"]["modified_utc"]
    )
    foreign = BuildSldprt(
        {**archive.streams, CORE_PROPERTIES: foreign_core},
        Template=data,
    )
    for name, value, reason in (
        ("UnownedStampActor", mutated, b"history stamp table slots"),
        ("ForeignCoreModifier", foreign, b"core modifier has a saved user owner"),
    ):
        path, pending = workspace / (name + ".SLDPRT"), workspace / (name + ".json")
        path.write_bytes(value)
        run("project", pending, {"source": path, "source_sha256": digest(value)}, reason)
        require(not pending.exists(), "an unowned actor wrote an output receipt")


def verify(audit, workspace):
    controls = {}
    for name in ("baseline_source_archive", "pinned_combined_candidate"):
        pin = audit[name]
        data, _, header, history = open_archive(pin)
        projected = project(data)
        require(
            len(history.Users) == 1
            and history.ModifierSlot(projected["source_save"]["last_modified_by"]) == 0,
            "single-user control differs",
        )
        controls[name] = {
            "archive_sha256": pin["sha256"],
            "header_sha256": digest(header),
            "revision_log_count": len(history.Revisions),
            "core_modifier_slot": 0,
        }
    probes = audit["saved_reads"]
    require(
        len(probes) == 6
        and all(name.endswith(("Edited", "Restored")) for name in probes),
        "expected three exact native edit and restoration pairs",
    )
    rows = {}
    for name, row in sorted(probes.items()):
        rows[name], last = verify_row(name, row, workspace)
    for name, edited in rows.items():
        if not name.endswith("Edited"):
            continue
        restored = rows[name.removesuffix("Edited") + "Restored"]
        require(
            edited["owned_modifications"][0]["tree_id"]
            == restored["owned_modifications"][0]["tree_id"],
            "restoration changed the observed native history owner",
        )
    verify_refusals(workspace, last)
    return {
        "native_build": audit["native_build"],
        "source_sdk_pin": audit["sdk_latest_checked_in_head"],
        "stock_and_generated": controls,
        "saves": rows,
        "wrong_slot_refused": True,
        "foreign_modifier_refused": True,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    audit = json.loads(pinned(args.audit, args.audit_sha256, 256 * 1024))
    with TemporaryDirectory(prefix="kit-saved-revision-actors-") as directory:
        result = verify(audit, Path(directory))
    result["audit_sha256"] = args.audit_sha256
    result["schema"] = "kit.research.solidworks.saved-revision-actors.v1"
    encoded = (
        json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()
    with args.out.open("xb") as file:
        file.write(encoded)
    print(digest(encoded))
