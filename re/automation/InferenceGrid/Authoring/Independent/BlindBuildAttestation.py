# SPDX-License-Identifier: MIT
"""Resolve working-file builds from pinned native source evidence."""
import json
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from BlindQualifiedReader import ReadQualified
from CaseEvidence import Observe
from MeasuredSource import FrozenSource, Measured
from OperationFields import Examples, ReadBytes, Require
from ProgressCapture import CaseKey, Read, ValidReport
from Records import digest
from VerifyRules import CheckFrozen


def OwnerSource(source, raw, evidence):
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    config = Path(evidence["config"]).absolute()
    settings = Read(config,evidence["config_sha256"])
    claim_path = Path(evidence["claim"]).absolute()
    Require(claim_path.parent == config.parent / "ProgressCapture", "claim outside owner directory")
    claim = Read(claim_path,evidence["claim_sha256"])
    case = ValidateSolid(claim["case"])
    identity = sha256(json.dumps(CaseKey(case),sort_keys=True).encode()).hexdigest()
    Require(claim_path.name == identity + ".json" and claim["normalized"] == case
            and claim["revision"] == settings["capture_revision"] and claim["host_sha256"] == settings["host_sha256"]
            and claim["request"]["case"] == claim["case"] and claim["request"]["snapshot"] == evidence["snapshot"],
            "source owner claim differs")
    folder = Path(claim["folder"]).absolute()
    Require(folder.resolve(strict=True) == folder, "redirected source owner folder")
    admission = Read(folder / "Admission.json",evidence["admission_sha256"])
    Require(admission == {k:v for k,v in claim.items() if k != "folder"}, "source owner admission differs")
    report = Read(folder / "Report.json",evidence["report_sha256"])
    ValidReport(report,folder,case)
    Require(report["measurements"]["configured_case"] == case, "source measurements differ")
    archives = {a["file"]:ReadBytes(Path(a["path"])) for a in report["archives"]}
    Require(len(archives) == len(report["archives"]), "duplicate source archives")
    samples = Examples(report["measurements"],archives,digest(report),observer=Observe)
    matches = [s for s in samples if s["source"] == source]
    if not matches:
        return None
    Require(len(matches) == 1 and matches[0]["raw"] == raw and isinstance(matches[0]["build"],str)
            and matches[0]["build"], "source owner build differs")
    Require(Read(config,evidence["config_sha256"]) == settings
            and Read(claim_path,evidence["claim_sha256"]) == claim
            and Read(folder / "Admission.json",evidence["admission_sha256"]) == admission
            and Read(folder / "Report.json",evidence["report_sha256"]) == report,
            "source receipt changed during read")
    sample = matches[0]
    return dict(build=sample["build"], source=source, checkpoint=sample["checkpoint"],
                native=digest(sample["native"]), provenance="owner_report", report=evidence["report_sha256"])


def Attest(path, source_pin, store_path, baseline, owner_evidence=()):
    path = Path(path).absolute()
    raw = ReadBytes(path)
    Require(sha256(raw).hexdigest() == source_pin, "working source changed")
    store = Path(store_path).absolute()
    Require(store.resolve(strict=True) == store, "redirected exposure store")
    found = []
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version = db.execute("PRAGMA data_version").fetchone()
        if db.execute("SELECT 1 FROM exposure WHERE token=? AND owner='training' LIMIT 1",
                      ("archive:" + source_pin,)).fetchone():
            args = SimpleNamespace(source=path,baseline=baseline)
            record,row,case,sample = FrozenSource(args,db)
            current,saved = Measured(row,source_pin,sample["checkpoint"])
            Require(current["tokens"] == case["tokens"] and saved == sample and saved["raw"] == raw,
                    "retained source changed")
            workers = [r[0] for r in db.execute("SELECT worker FROM exposure WHERE token=? AND owner='training'",
                                               ("archive:"+source_pin,))]
            Require(any(all(db.execute("SELECT owner FROM exposure WHERE worker=? AND token=?",(worker,t)).fetchone() == ("training",)
                            for t in case["tokens"]) for worker in workers), "retained case exposure incomplete")
            CheckFrozen(record)
            found.append(dict(build=sample["build"],source=source_pin,checkpoint=sample["checkpoint"],
                              native=digest(sample["native"]),provenance="retained",baseline=baseline))
        Require(db.execute("PRAGMA data_version").fetchone() == version, "exposure changed during attestation")
    for evidence in owner_evidence:
        candidate = OwnerSource(source_pin,raw,evidence)
        if candidate is not None:
            found.append(candidate)
    Require(found, "no verified native build for working source")
    builds = {item["build"] for item in found}
    Require(len(builds) == 1, "conflicting native build evidence")
    Require(ReadBytes(path) == raw, "working source changed during attestation")
    return dict(source=source_pin, build=next(iter(builds)), evidence=found)


def ReadAttested(profile, prepared, source_row, store_path, baseline, model_pin, cycle_pin, proof_pin, targets, owner_evidence=()):
    attestations = {pin:Attest(path,pin,store_path,baseline,owner_evidence) for pin,path in targets.items()}
    builds = {pin:item["build"] for pin,item in attestations.items()}
    result = ReadQualified(profile,prepared,source_row,store_path,model_pin,cycle_pin,proof_pin,targets,builds)
    result["build_attestations"] = attestations
    return result
