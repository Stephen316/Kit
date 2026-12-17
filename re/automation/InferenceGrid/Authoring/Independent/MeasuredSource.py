# SPDX-License-Identifier: MIT
from hashlib import sha256
import json
from pathlib import Path
import sys

from CaseEvidence import CaseEvidence, CompareNative
from OperationFields import Require
from Records import digest
from ReplayRetained import Candidates, ReadBytes
from VerifyRules import CheckFrozen


def FrozenSource(args, db):
    payload = db.execute("SELECT payload FROM frozen WHERE identity=?", (args.baseline,)).fetchone()
    Require(payload is not None, "unknown frozen registry")
    record = json.loads(payload[0])
    Require(digest(record) == args.baseline, "changed frozen registry")
    CheckFrozen(record)
    sys.path.insert(0, str(Path(record["reader"])/"src"))
    guard = Path(record["supervisor"]).parent/"Status.json"
    frozen = ReadBytes(guard)
    Require(sha256(frozen).hexdigest()==record["pins"][str(guard.resolve())], "changed native roster")
    groups, _, _ = Candidates(json.loads(frozen), None)
    data = ReadBytes(args.source)
    source = sha256(data).hexdigest()
    Require(db.execute("SELECT 1 FROM exposure WHERE token=? AND owner='training' LIMIT 1",
                       ("archive:"+source,)).fetchone(), "no retained training archive for automatic build")
    recipes = {slot.removeprefix("switch/") for slot in record["registry"]["rules"]}
    rows = {}
    for group in groups.values():
        for row in group:
            run, identity, sample, _ = row
            if sample["case"]["recipe"] in recipes:
                rows.setdefault(run,{})[identity] = row
    matches = []
    for run, cases in rows.items():
        for path in run.glob("NativeCheckpoints/*/*.json"):
            Require(path.resolve(strict=True)==path, "redirected checkpoint")
            checkpoint = json.loads(ReadBytes(path))
            if source not in checkpoint["files"].values():
                continue
            Require(path.stem==digest(checkpoint) and checkpoint["exhausted"] is None
                    and len(checkpoint["outcomes"])==1, "invalid source checkpoint")
            key, outcome = next(iter(checkpoint["outcomes"].items()))
            identity = "solidworks:"+key[:16]
            Require(outcome is None and identity in cases, "unverified source owner")
            matches.append((cases[identity],path.stem))
    Require(len(matches)==1,"no unique retained source checkpoint")
    row, checkpoint = matches[0]
    case, sample = Measured(row,source,checkpoint)
    Require(sample["raw"]==data and isinstance(sample["build"],str) and sample["build"],
            "unbound build measurement")
    return record,row,case,sample


def Measured(row, source, checkpoint):
    case = CaseEvidence(row)
    samples = [s for s in case["samples"] if s["source"]==source]
    Require(len(samples)==1 and samples[0]["checkpoint"]==checkpoint, "wrong retained save")
    return case,samples[0]


def ConfirmSource(args, db, retained, projection):
    record,row,case,sample = retained
    slot = projection["slot"]
    worker = record["registry"]["rules"][slot]["worker"]
    Require(slot.removeprefix("switch/")==case["case"]["recipe"]
            and projection["source"]==sample["source"] and projection["build"]==sample["build"],
            "projection disagrees with capture identity")
    current, saved = Measured(row, sample["source"], sample["checkpoint"])
    Require(case["tokens"]==current["tokens"] and sample==saved
            and ReadBytes(args.source)==sample["raw"], "retained input changed")
    Require(all(db.execute("SELECT owner FROM exposure WHERE worker=? AND token=?",
                           (worker,t)).fetchone()==("training",) for t in case["tokens"]),
            "automatic build requires recorded training exposure")
    CompareNative(worker,projection["fields"],sample["native"])
    CheckFrozen(record)
    projection["measured_source"] = dict(checkpoint=sample["checkpoint"],source=case["source"],
        native=digest(sample["native"]),build=sample["build"],archive=sample["source"],
        fields=sorted(projection["fields"]),exposure="training")
