# SPDX-License-Identifier: MIT
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from contextlib import closing

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2])]
from CaseEvidence import CaseEvidence
from OperationFields import Require
from ReplayRetained import Candidates, ReadBytes, SourceKey
from Records import digest
from RetainedCycle import ROOT, Clean, Pin
from VerifyRules import CheckFrozen, CompareCase, ProjectCase


def LoadProof(db, baseline, slot):
    row = db.execute("SELECT payload FROM frozen WHERE identity=?", (baseline,)).fetchone()
    Require(row is not None, "unknown frozen registry")
    record = json.loads(row[0])
    Require(digest(record) == baseline and slot in record["registry"]["rules"], "unknown rule or altered baseline")
    worker = record["registry"]["rules"][slot]["worker"]
    Require(worker not in record["held"] and not db.execute(
        "SELECT 1 FROM refused WHERE baseline=? AND slot=?", (baseline,slot)).fetchone(),
        "rule has unresolved exposure or failure")
    return record


def CheckOwners(db, worker, owners):
    for owner, tokens in owners:
        for token in tokens:
            Require(db.execute("SELECT owner FROM exposure WHERE worker=? AND token=?",
                               (worker,token)).fetchone() == (owner,), "validation case was withdrawn or exposed")


def Project(args, db):
    return BatchProjector()(args, db)


def BatchProjector():
    verified=set()

    def Read(args,db):
        return _Project(args,db,verified)
    return Read


def _Project(args, db, verified):
    raw = ReadBytes(args.validation)
    report = json.loads(raw)
    slot = args.slot
    Require(report["baseline"] == args.baseline and slot in report["qualified"] and slot not in report["held"],
            "rule is not independently qualified")
    revision = Pin(ROOT)
    Clean(ROOT,revision)
    record = LoadProof(db,args.baseline,slot)
    CheckFrozen(record)
    item = record["registry"]["rules"][slot]
    proof = report["qualified"][slot]
    Require(proof == dict(item,evidence=proof["evidence"]) and len(proof["evidence"]) >= 2,
            "incomplete independent qualification")
    sys.path.insert(0,str(Path(record["reader"])/"src"))
    snapshot = Path(report["snapshot"])
    saved = ReadBytes(snapshot)
    Require(sha256(saved).hexdigest() == report["snapshot_sha256"], "snapshot changed")
    groups, _, pins = Candidates(json.loads(saved),None)
    Require(pins == report["source_pins"], "capture results changed")
    rows = {tuple(SourceKey(row)):row for group in groups.values() for row in group
            if row[2]["case"]["recipe"] == slot.removeprefix("switch/")}
    owners, used, builds = [], set(), set()
    pending=set()
    for evidence in proof["evidence"]:
        row = rows[tuple(evidence["source"])]
        case = CaseEvidence(row)
        owner = digest(dict(baseline=args.baseline,slot=slot,source=list(SourceKey(row))))
        Require(used.isdisjoint(case["tokens"]), "duplicate validation evidence")
        used.update(case["tokens"])
        builds.update(sample["build"] for sample in case["samples"])
        owners.append((owner,case["tokens"]))
        CheckOwners(db,item["worker"],owners[-1:])
        fingerprint=digest([revision,args.baseline,slot,sha256(raw).hexdigest(),
                            sha256(saved).hexdigest(),evidence,case["case"],case["source"],case["tokens"],
                            [[sample["source"],sha256(sample["raw"]).hexdigest(),sample["build"],
                              sample["checkpoint"],digest(sample["native"])] for sample in case["samples"]]])
        if fingerprint not in verified:
            with TemporaryDirectory() as directory:
                Require(CompareCase(record,slot,case,Path(directory)) == evidence, "native evidence changed")
            pending.add(fingerprint)
    Require(builds == {args.build}, "different native build")
    data = ReadBytes(args.source,256*1024*1024)
    source = sha256(data).hexdigest()
    with TemporaryDirectory() as directory:
        fields = ProjectCase(record,slot,dict(source=source,raw=data,build=args.build),Path(directory))
    Require(sorted(fields) == record["fields"][slot], "partial field roster")
    Require(ReadBytes(args.validation) == raw and ReadBytes(snapshot) == saved
            and Candidates(json.loads(saved),None)[2] == pins and ReadBytes(args.source,256*1024*1024) == data,
            "input changed during read")
    Clean(ROOT,revision)
    CheckFrozen(record)
    Require(LoadProof(db,args.baseline,slot) == record, "validation withdrawn")
    CheckOwners(db,item["worker"],owners)
    verified.update(pending)
    return dict(revision=revision,source=source,build=args.build,slot=slot,rule=item["rule"],fields=fields,
                baseline=args.baseline,validation_sha256=sha256(raw).hexdigest(),independent_cases=len(owners),
                scope="registered_fields_only",portable_complete=False,native_acceptance="not_established")


def Main():
    parser = ArgumentParser(allow_abbrev=False)
    for name in ("store","validation","source","output"):
        parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--slot",default="auto")
    parser.add_argument("--baseline",required=True)
    parser.add_argument("--build",default="auto")
    args = parser.parse_args()
    Require(not args.output.exists() and not args.output.is_symlink(),"output already exists")
    path = args.store.resolve(strict=True)/"Exposure.sqlite3"
    Require(path.resolve(strict=True)==path,"redirected evidence store")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        retained = None
        if args.build=="auto":
            from MeasuredSource import FrozenSource, ConfirmSource
            retained = FrozenSource(args,db)
            args.build = retained[-1]["build"]
        route = None
        if args.slot=="auto":
            from SelectQualified import Select
            args.slot,route = Select(args,db)
        projection = Project(args,db)
        if route is not None:
            Require(all(route[key]==projection[key] for key in ("source","validation_sha256")),
                    "input changed during automatic selection")
            projection["selection"] = route
        if retained is not None:
            ConfirmSource(args,db,retained,projection)
    payload = json.dumps(projection,sort_keys=True,allow_nan=False,indent=2)
    with args.output.open("x",encoding="utf-8") as stream:
        stream.write(payload+"\n")


if __name__ == "__main__":
    Main()
