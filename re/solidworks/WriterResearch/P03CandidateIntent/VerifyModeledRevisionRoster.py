"""Check the model-driven revision prefix against independent pinned saves."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(HERE.parent), str(ROOT / "src")]

from ReadSavedRevisionActors import ReadModelSaveHistory
from VerifySavedRevisionActors import open_archive, require
from WriteModelRevisionRoster import SCHEMA
from WriteSourceCoreHistory import digest, pinned
from convert.adapters.solidworks.Container.Archive import ContainerMo

WRITER = HERE / "WriteModelRevisionRoster.py"


def request(history):
    return {
        "schema": SCHEMA,
        "actors": list(history.Users),
        "next_tree_id": history.NextTreeId,
        "session_stamp": history.SessionStamp,
        "features": [
            {
                "tree_id": row.TreeId,
                "name": row.Name,
                "events": [
                    {"actor": history.Users[event.UserSlot], "seconds": event.Time}
                    for event in row.Events
                ],
            }
            for row in history.Revisions
        ],
    }


def publish(workspace, name, intent, error=None):
    raw = json.dumps(intent, sort_keys=True, ensure_ascii=False).encode()
    source = workspace / (name + ".json")
    target = workspace / (name + ".bin")
    source.write_bytes(raw)
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(WRITER),
            "--intent",
            str(source),
            "--intent-sha256",
            digest(raw),
            "--out",
            str(target),
        ],
        check=False,
        capture_output=True,
        timeout=30,
    )
    if error is not None:
        require(
            result.returncode == 1 and error in result.stderr and not target.exists(),
            "invalid modeled actor produced an output",
        )
        return None
    require(result.returncode == 0, f"revision writer failed: {result.stderr!r}")
    value = target.read_bytes()
    require(
        result.stdout.strip().decode("ascii") == digest(value), "revision prefix pin"
    )
    return value


def verify(audit, workspace):
    sources = {name: row["archive"] for name, row in audit["saved_reads"].items()}
    sources["OriginalStock"] = audit["baseline_source_archive"]
    sources["GeneratedInput"] = audit["pinned_combined_candidate"]
    result = {}
    for name, pin in sorted(sources.items()):
        _, archive, header, history = open_archive(pin)
        intent = request(history)
        generated = publish(workspace, name, intent)
        require(
            generated == header[: history.RevisionEnd],
            "complete revision prefix differs",
        )
        result[name] = {
            "archive_sha256": pin["sha256"],
            "prefix_sha256": digest(generated),
            "bytes": len(generated),
            "actors": len(intent["actors"]),
        }
        if name == "Probe3Restored":
            baseline = archive, header, history, intent

    archive, header, history, intent = baseline
    old_actors = tuple(intent["actors"])
    actors = ("Design & Owner", "Desk <Éditor>")
    intent["actors"] = list(actors)
    for feature in intent["features"]:
        for event in feature["events"]:
            event["actor"] = actors[old_actors.index(event["actor"])]
    owned = next(
        row for row in intent["features"] if row["events"][-1]["actor"] == actors[1]
    )
    owned["events"][-1]["seconds"] -= 1
    generated = publish(workspace, "Authored", intent)
    readback = ReadModelSaveHistory(
        generated + header[history.RevisionEnd :], ContainerMo(archive.streams)
    )
    require(
        request(readback) == intent and generated != header[: history.RevisionEnd],
        "independent typed readback lost newly authored events",
    )
    repeated = publish(workspace, "Repeat", intent)
    require(generated == repeated, "separate revision generation changed output")

    owned["events"][-1]["actor"] = "Unregistered Editor"
    publish(workspace, "Foreign", intent, b"actual roster user")
    owned["events"][-1]["actor"] = actors[1]
    owned["events"][0]["actor"] = actors[1]
    publish(
        workspace, "UnsupportedCreator", intent, b"creation requires the original user"
    )
    owned["events"][0]["actor"] = actors[0]
    owned["events"][-1]["seconds"] = owned["events"][0]["seconds"] - 1
    publish(workspace, "ReversedClock", intent, b"revision clocks must follow event order")
    return {
        "sources": result,
        "independent_intent_sha256": digest(generated),
        "refused": [
            "unregistered_modifier",
            "unmeasured_creation_actor",
            "reversed_clock",
        ],
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    audit = json.loads(pinned(args.audit, args.audit_sha256, 256 * 1024))
    with TemporaryDirectory(prefix="kit-modeled-revision-roster-") as directory:
        result = verify(audit, Path(directory))
    result["schema"] = "kit.research.solidworks.modeled-revision-roster-proof.v1"
    result["audit_sha256"] = args.audit_sha256
    raw = (
        json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()
    with args.out.open("xb") as file:
        file.write(raw)
    print(digest(raw))
