"""Verify source creation history against pinned P03 native saves in fresh processes."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from VerifyConfigRoot import CAPTURE_REVISION, principal_captures, require
from convert.adapters.solidworks.Container.Container import SldprtArchive

TOOL = HERE / "WriteSourceCoreHistory.py"
CORE_PROPERTIES = "docProps/core.xml"
ELEMENTS_TAG = "{http://purl.org/dc/elements/1.1/}"
TERMS_TAG = "{http://purl.org/dc/terms/}"


def digest(data):
    return sha256(data).hexdigest()


def run(action, output, options, expected_error=None):
    command = [sys.executable, "-I", "-B", str(TOOL), action, "--output", str(output)]
    for name, value in options.items():
        command.extend(("--" + name.replace("_", "-"), str(value)))
    result = subprocess.run(command, capture_output=True, check=False, timeout=30)
    if expected_error is not None:
        require(
            result.returncode == 1 and expected_error in result.stderr,
            f"missing process rejection: {result.stderr!r}",
        )
        return None
    require(result.returncode == 0, f"source history process failed: {result.stderr!r}")
    value = output.read_bytes()
    require(result.stdout.strip().decode("ascii") == digest(value), "output pin")
    return value


def verify(workspace):
    rows = []
    baseline = None
    for recipe, asset, data, _, _ in principal_captures():
        if recipe != "P03":
            continue
        key = Path(asset["path"]).stem
        source = workspace / f"{key}.SLDPRT"
        source.write_bytes(data)
        projection = workspace / f"{key}.json"
        source_options = {"source": source, "source_sha256": asset["sha256"]}
        projected = run("project", projection, source_options)
        evidence = json.loads(projected)
        source_save = evidence["source_save"]
        options = {
            "evidence": projection,
            "evidence_sha256": digest(projected),
            "modified_by": source_save["last_modified_by"],
            "modified_utc": source_save["modified_utc"],
        }
        original = SldprtArchive.from_bytes(data).require(CORE_PROPERTIES)
        rebuilt = run("generate", workspace / f"{key}.xml", options)
        require(rebuilt == original, "whole native core member reconstruction")
        rows.append(
            {
                "configuration_index": evidence["configuration_index_sha256"],
                "projected_evidence": digest(projected),
                "regenerated_core": digest(rebuilt),
                "source": asset["sha256"],
            }
        )
        if key.endswith("baseline-a"):
            baseline = source_options, options, source_save["created_utc"]

    require(len(rows) == 8 and baseline is not None, "complete P03 discovery cohort")
    source_options, options, created = baseline
    modifier = "Writer & <Native>"
    modified = "2026-12-01T12:15:00Z"
    fresh = {**options, "modified_by": modifier, "modified_utc": modified}
    output = workspace / "Fresh.xml"
    first = run("generate", output, fresh)
    require(first == run("generate", workspace / "Repeat.xml", fresh), "repeat equality")
    core = ElementTree.fromstring(first)
    require(
        core.findtext(ELEMENTS_TAG + "lastModifiedBy") == modifier
        and core.findtext(TERMS_TAG + "created") == created
        and core.findtext(TERMS_TAG + "modified") == modified,
        "independent XML inspection",
    )

    older = {**fresh, "modified_utc": "2026-07-01T12:15:00Z"}
    wrong_pin = {**source_options, "source_sha256": "0" * 64}
    older_output = workspace / "Older.xml"
    wrong_output = workspace / "Wrong.json"
    run("generate", older_output, older, b"precedes the retained source save")
    run("project", wrong_output, wrong_pin, b"SHA-256 differs")
    run("generate", output, fresh, b"File exists")
    require(
        not older_output.exists()
        and not wrong_output.exists()
        and output.read_bytes() == first,
        "failed process preserves output ownership",
    )
    return {
        "capture_revision": CAPTURE_REVISION,
        "control_count": len(rows),
        "fresh_core_sha256": digest(first),
        "native_acceptance": False,
        "rejected_contrasts": 3,
        "rows": sorted(rows, key=lambda row: row["source"]),
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--expected-report", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="kit-source-core-history-") as directory:
        report = verify(Path(directory))
    if args.expected_report is not None:
        require(report == json.loads(args.expected_report.read_bytes()), "report differs")
    print(json.dumps(report, sort_keys=True, indent=2))
