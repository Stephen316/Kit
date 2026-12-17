# SPDX-License-Identifier: MIT
from hashlib import sha256
import json
from pathlib import Path
import sys

from CaseEvidence import CaseEvidence
from OperationFields import Require
from ReplayRetained import Candidates, ReadBytes
from Records import digest
from VerifyRules import CheckFrozen


def Shape(data):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import DecodeNative

    archive = SldprtArchive.from_bytes(data)
    model = DecodeNative(archive.streams["swXmlContents/KeyWords"],
                         archive.streams["Contents/Config-0-ResolvedFeatures"])
    Require(model.features, "missing feature tree")
    return digest([(feature.xml_tag, feature.kind, sorted(d.kind for d in feature.dimensions))
                   for feature in model.features])


def Training(db, record, groups, slot, build):
    worker = record["registry"]["rules"][slot]["worker"]
    consumed = set()
    signatures = []
    cases = []
    for group in groups.values():
        for row in group:
            if row[2]["case"]["recipe"] != slot.removeprefix("switch/"):
                continue
            case = CaseEvidence(row)
            tokens = case["tokens"]
            if not consumed.isdisjoint(tokens):
                continue
            Require(all(db.execute("SELECT owner FROM exposure WHERE worker=? AND token=?",
                                   (worker,token)).fetchone()==("training",) for token in tokens),
                    "routing input outside worker training exposure")
            consumed.update(tokens)
            samples = case["samples"]
            if {sample["build"] for sample in samples} != {build}:
                continue
            signatures.append({Shape(s["raw"]) for s in samples})
            cases.append(digest(tokens))
            if len(cases)==2:
                return signatures[0] & signatures[1], cases
    raise ValueError("insufficient disjoint training controls for "+slot)


def Select(args,db):
    raw = ReadBytes(args.validation)
    report = json.loads(raw)
    row = db.execute("SELECT payload FROM frozen WHERE identity=?",(args.baseline,)).fetchone()
    Require(row is not None, "unknown frozen registry")
    record = json.loads(row[0])
    Require(digest(record)==args.baseline==report["baseline"],"different routing baseline")
    rules = record["registry"]["rules"]
    qualified, held = set(report["qualified"]),set(report["held"])
    Require(qualified and qualified.isdisjoint(held) and qualified | held == set(rules),
            "incomplete or conflicting rule roster")
    CheckFrozen(record)
    sys.path.insert(0,str(Path(record["reader"])/"src"))
    source = ReadBytes(args.source,256*1024*1024)
    shape = Shape(source)
    guard = Path(record["supervisor"]).parent/"Status.json"
    frozen = ReadBytes(guard)
    Require(sha256(frozen).hexdigest()==record["pins"][str(guard.resolve())],"changed training roster")
    groups, _, _ = Candidates(json.loads(frozen),None)
    matches = []
    proofs = {}
    for slot in sorted(qualified):
        signatures, cases = Training(db, record, groups, slot, args.build)
        proofs[slot] = dict(cases=cases,shapes=sorted(signatures))
        if shape in signatures:
            matches.append(slot)
    Require(len(matches)==1,"no unique qualified feature structure")
    return matches[0],dict(shape=shape,training=proofs,source=sha256(source).hexdigest(),
                           validation_sha256=sha256(raw).hexdigest())
