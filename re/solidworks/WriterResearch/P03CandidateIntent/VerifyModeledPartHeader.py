"""Verify whole modeled headers across discovery controls and six saved revisions."""

from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(HERE.parent), str(ROOT / "src")]

from HeaderSelf import ReadHeaderSelf
from HeaderTail import FrameValues, ReadHeaderTail
from VerifyConfigRoot import principal_captures
from VerifyModeledRevisionRoster import request as revision_request
from VerifySavedRevisionActors import open_archive, require
from WriteModelRevisionRoster import make_roster, open_revision_prefix
from WriteModeledPartHeader import SCHEMA
from WriteSourceCoreHistory import digest, pinned
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Container.Container import SldprtArchive

WRITER = HERE / "WriteModeledPartHeader.py"


def project(header):
    from ReadSavedRevisionActors import ReadModelSaveHistory

    history = ReadModelSaveHistory(header, 19000)
    revision = revision_request(history)
    typed = open_revision_prefix(make_roster(revision))
    cursor = ArchiveCursor(
        header,
        history.RevisionEnd,
        typed.next_index,
        {number: name for name, number in typed.classes.items()},
        {},
    )
    external = ReadHeaderSelf(cursor, 19000)
    saved_radius = unpack_from("<10d", header, cursor.Offset + 58)[-1]
    tail = ReadHeaderTail(cursor, 19000)
    return {
        "schema": SCHEMA,
        "revision": revision,
        "file": {
            "path": external.File.FilePath,
            "title": external.File.Title,
            "configuration": external.File.ConfigName,
        },
        "created": tail.CreationTime,
        "modified": external.ModifiedTime,
        "updated": tail.UpdateTime,
        "body_stamp": tail.BodyStamp,
        "license_flag": tail.LicenseFlag,
        "license_type": tail.LicenseType,
        "visible_sketches": tail.VisibleSketches,
        "bounds_m": [list(tail.Bounds.Minimum), list(tail.Bounds.Maximum)],
    }, saved_radius != FrameValues(tail.Bounds)[-1]


def publish(workspace, name, request, rejection=None):
    data = json.dumps(request, ensure_ascii=False, sort_keys=True).encode()
    intent = workspace / (name + ".json")
    output = workspace / (name + ".bin")
    intent.write_bytes(data)
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(WRITER),
            "--intent",
            str(intent),
            "--intent-sha256",
            digest(data),
            "--out",
            str(output),
        ],
        capture_output=True,
        check=False,
        timeout=30,
    )
    if rejection is not None:
        require(
            result.returncode == 1
            and rejection in result.stderr
            and not output.exists(),
            "invalid part header published",
        )
        return None
    require(result.returncode == 0, f"modeled header process failed: {result.stderr!r}")
    raw = output.read_bytes()
    require(result.stdout.strip().decode("ascii") == digest(raw), "header pin differs")
    return raw


def verify(audit, workspace):
    controls = []
    for _, asset, data, _, _ in principal_captures():
        archive = SldprtArchive.from_bytes(data)
        header = archive.require("Header2")
        require(
            header == archive.require("Contents/Config-0-ModelHeader"),
            "recorded header copies differ",
        )
        controls.append((Path(asset["path"]).stem, asset["sha256"], header))
    require(len(controls) == 14, "principal archive cohort differs")
    for name, row in sorted(audit["saved_reads"].items()):
        _, _, header, _ = open_archive(row["archive"])
        controls.append((name, row["archive"]["sha256"], header))
    result = {}
    for name, source_pin, header in controls:
        request, distinguishes_radius = project(header)
        raw = publish(workspace, name, request)
        require(raw == header, f"{name}: entire modeled header differs")
        result[name] = {
            "source_sha256": source_pin,
            "header_sha256": digest(raw),
            "bytes": len(raw),
            "distinguishes_radius_arithmetic": distinguishes_radius,
        }
        if name == "Probe3Restored":
            authored = request
    require(
        sum(item["distinguishes_radius_arithmetic"] for item in result.values()) >= 2,
        "native rounding controls do not distinguish the expressions",
    )
    authored["file"] = {
        "path": "",
        "title": "New Research Part",
        "configuration": "Default",
    }
    authored["bounds_m"] = [[-0.007, -0.003, 0.0], [0.026, 0.028, 0.0129]]
    authored["visible_sketches"] = not authored["visible_sketches"]
    authored["modified"] += 12
    authored["updated"] += 9
    raw = publish(workspace, "Authored", authored)
    require(
        project(raw)[0] == authored and raw == publish(workspace, "Repeat", authored),
        "independent typed readback lost freshly modeled fields",
    )
    changed = deepcopy(authored)
    changed["updated"] = changed["modified"] + 1
    publish(workspace, "BadClock", changed, b"invalid target save clocks")
    changed = deepcopy(authored)
    changed["bounds_m"].reverse()
    publish(workspace, "BadBounds", changed, b"ordered finite bounds")
    return {
        "controls": result,
        "independent_header_sha256": digest(raw),
        "malformed_refusals": ["reversed_bounds", "later_update"],
        "exact_native_header_count": len(result),
        "native_acceptance": False,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    audit = json.loads(pinned(args.audit, args.audit_sha256, 256 * 1024))
    with TemporaryDirectory(prefix="kit-modeled-part-header-") as directory:
        result = verify(audit, Path(directory))
    result["schema"] = "kit.research.solidworks.modeled-part-header-proof.v1"
    result["audit_sha256"] = args.audit_sha256
    data = (
        json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()
    with args.out.open("xb") as file:
        file.write(data)
    print(digest(data))
