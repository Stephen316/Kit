# SPDX-License-Identifier: MIT
from argparse import ArgumentParser
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

KAuthoring = Path(__file__).resolve().parent.parent
KRoot = KAuthoring.parents[3]
sys.path[:0] = [str(KAuthoring), str(KAuthoring.parents[1]), str(Path(__file__).parent)]

from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
from InferenceGrid.FeatureCatalogue import ReadCatalogue
from OperationFields import Require
from Records import digest
from SelectRefill import SelectRefill
from VerifyRules import CheckFrozen


# a read transaction binds all failed and exposed identities without opening a writable gate store
def RunRefill(args):
    Require(not args.output.exists() and not args.output.is_symlink(), "use an unused output directory")
    store = args.store.resolve(strict=True)
    raw = args.supervisor.read_bytes()
    supervisor = json.loads(raw)
    snapshot = args.supervisor.parent / "Status.json"
    state_raw = snapshot.read_bytes()
    Require(sha256(state_raw).hexdigest() == supervisor["snapshot"], "owner snapshot changed")
    revision = subprocess.check_output(["git", "-C", str(KRoot), "rev-parse", "HEAD"], text=True).strip()
    catalogue = ReadCatalogue(KRoot / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json", None)
    reserved = set()
    for path in args.reserved:
        prior = json.loads(path.read_bytes())
        reserved.update(t for b in prior["batches"].values() for c in b.values() for t in c["tokens"])
    with closing(sqlite3.connect(store.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT payload FROM frozen WHERE identity=?", (args.baseline,)).fetchone()
        Require(row is not None, "unknown frozen baseline")
        record = json.loads(row[0])
        Require(digest(record) == args.baseline, "frozen baseline changed")
        Require(Path(record["supervisor"]).resolve() == args.supervisor.resolve(), "wrong supervisor")
        print("checking frozen input pins", file=sys.stderr, flush=True)
        CheckFrozen(record)
        exposure = {row[0] for row in db.execute("SELECT DISTINCT token FROM exposure")}
        refused = {row[0] for row in db.execute("SELECT DISTINCT slot FROM refused")}
        print("selecting independent authoring inputs", file=sys.stderr, flush=True)
        report = SelectRefill(catalogue, revision, json.loads(state_raw), record, args.baseline,
                              exposure, refused, reserved, args.slot)
        CheckFrozen(record)
    Require(args.supervisor.read_bytes() == raw and snapshot.read_bytes() == state_raw,
            "owner inputs changed during selection")
    report["supervisor_sha256"] = sha256(raw).hexdigest()
    report["reserved_sha256"] = digest(sorted(reserved))
    report["selector_inputs"] = {p.name: sha256(p.read_bytes()).hexdigest()
                                  for p in Path(__file__).parent.glob("*.py")}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(exist_ok=False)
    for mode, samples in report["batches"].items():
        path = args.output / (mode + "Cases.json")
        path.write_text(json.dumps(dict(schema_version=1, cases=[c["override"] for c in samples.values()]),
                                   indent=2, sort_keys=True) + "\n", encoding="utf-8")
        plan = BuildAuthorPlan({"solidworks": catalogue}, revision, path, mode)
        Require(plan["samples"] == {k: c["selection"] for k, c in samples.items()}, "refill replay changed")
        (args.output / (mode + "Plan.json")).write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (args.output / "Selection.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(dict(status=report["status"], assigned=len(report["assigned"]), held=report["held"])))
    return 0 if report["assigned"] else 3


# this command only prepares replayable inputs for a separately authorized native owner
def Main():
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("--supervisor", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--reserved", type=Path, action="append", default=[])
    parser.add_argument("--slot", action="append", default=[],
                        help="select only this frozen rule slot; repeat for multiple slots")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        return RunRefill(args)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(1, "independent refill refused: " + str(error) + "\n")


if __name__ == "__main__":
    sys.exit(Main())
