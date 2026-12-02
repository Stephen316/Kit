"""Verify that modeled standalone save clocks reach every bounded member."""

from argparse import ArgumentParser
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(HERE.parent), str(ROOT / "src")]

from BuildModeledSaveOwners import SCHEMA
from CmgrIndex import KConfigurationIndex, ReadCmgrIndex
from VerifyModeledPartHeader import project as project_header
from VerifyPartFraming import archive_time
from VerifySavedRevisionActors import open_archive, require
from WriteSourceCoreHistory import (
    CORE_PROPERTIES,
    MODEL_HEADER,
    digest,
    pinned,
    project,
)
from convert.adapters.solidworks.Core.Properties.ReadSummarySave import ReadSummarySave

WRITER = HERE / "BuildModeledSaveOwners.py"


def publish(workspace, name, request, rejection=None):
    source = workspace / (name + ".json")
    destination = workspace / name
    data = json.dumps(request, ensure_ascii=False, sort_keys=True).encode()
    source.write_bytes(data)
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(WRITER),
            "--intent",
            str(source),
            "--intent-sha256",
            digest(data),
            "--out-directory",
            str(destination),
        ],
        capture_output=True,
        check=False,
        timeout=30,
    )
    if rejection is not None:
        require(
            result.returncode == 1
            and rejection in result.stderr
            and not destination.exists(),
            "rejected save wrote output",
        )
        return None
    require(result.returncode == 0, f"save owners process refused: {result.stderr!r}")
    raw = (destination / "GeneratedSaveOwners.json").read_bytes()
    receipt = json.loads(raw)
    require(result.stdout.strip().decode("ascii") == digest(raw), "save receipt digest")
    require(receipt["part_archive_generated"] is False, "research member-only receipt")
    members = {key: (destination / key).read_bytes() for key in receipt["members"]}
    require(
        {key: digest(value) for key, value in members.items()} == receipt["members"],
        "saved members differ from receipt",
    )
    return receipt, members


def verify(audit, workspace):
    sources = {name: row["archive"] for name, row in audit["saved_reads"].items()}
    sources["OriginalStock"] = audit["baseline_source_archive"]
    sources["GeneratedInput"] = audit["pinned_combined_candidate"]
    rows = {}
    for name, pin in sorted(sources.items()):
        data, archive, header, _ = open_archive(pin)
        request = {
            "schema": SCHEMA,
            "header": project_header(header)[0],
            "modifier": project(data)["source_save"]["last_modified_by"],
            "configuration_geometry_stamp": ReadCmgrIndex(
                archive.require(KConfigurationIndex), 19000
            ).GeometryStamp,
        }
        receipt, members = publish(workspace, name, request)
        require(
            all(archive.require(key) == value for key, value in members.items()),
            f"{name}: whole generated save member differs",
        )
        rows[name] = {
            "source_sha256": pin["sha256"],
            "member_sha256": receipt["members"],
        }
        if name == "Probe3Restored":
            authored = deepcopy(request)
    model = authored["header"]
    previous = tuple(model["revision"]["actors"])
    current = ("New Editor", "Fresh & Writer")
    model["revision"]["actors"] = list(current)
    for feature in model["revision"]["features"]:
        for event in feature["events"]:
            event["actor"] = current[previous.index(event["actor"])]
    authored["modifier"] = current[1]
    authored["configuration_geometry_stamp"] += 1
    model["file"]["title"] = "One Explicit Save"
    model["modified"] += 17
    model["updated"] += 11
    model["revision"]["session_stamp"] += 3
    receipt, members = publish(workspace, "Authored", authored)
    saved_core = ReadSummarySave(members[CORE_PROPERTIES])
    index = ReadCmgrIndex(members[KConfigurationIndex], 19000)
    modified = model["modified"]
    require(
        project_header(members[MODEL_HEADER])[0] == model
        and members[MODEL_HEADER] == members["Header2"]
        and saved_core["last_modified_by"] == current[1]
        and datetime.fromisoformat(saved_core["modified_utc"]).timestamp() == modified
        and datetime.fromisoformat(saved_core["created_utc"]).timestamp()
        == model["created"]
        and index.LastSavedTime == modified
        and index.SessionStamp == model["revision"]["session_stamp"]
        and index.GeometryStamp == authored["configuration_geometry_stamp"]
        and archive_time(receipt["dos_utc_clock"]) == modified - modified % 2,
        "authored save identity and clocks do not agree across members",
    )
    require(
        publish(workspace, "Repeat", authored) == (receipt, members),
        "authored save is not deterministic",
    )
    authored["modifier"] = "Foreign Editor"
    publish(workspace, "Foreign", authored, b"target modifier must belong")
    return {"controls": rows, "authored": receipt, "foreign_modifier_refused": True}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    audit = json.loads(pinned(args.audit, args.audit_sha256, 256 * 1024))
    with TemporaryDirectory(prefix="kit-modeled-save-owners-") as directory:
        proof = verify(audit, Path(directory))
    proof["schema"] = "kit.research.solidworks.modeled-save-owners-proof.v1"
    proof["audit_sha256"] = args.audit_sha256
    data = (
        json.dumps(proof, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()
    with args.out.open("xb") as file:
        file.write(data)
    print(digest(data))
