# SPDX-License-Identifier: MIT
"""Run the frozen blind experiment one guarded capture at a time."""
import json
import sqlite3
import subprocess
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from BlindControlResume import Consume, ReadRole
from BlindDepthLearning import Project
from BlindDispatch import Dispatch, FreezeTraining
from ExtrusionDimensions import Dimensions
from OperationFields import ReadBytes, Require
from ProgressCapture import Read
from Records import digest
from ReplayRetained import SourceKey


def Exposure(path):
    path = Path(path).absolute()
    Require(path.resolve(strict=True) == path, "redirected exposure store")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        return {r[0] for r in db.execute("SELECT DISTINCT token FROM exposure")}


def Reports(directory, role):
    path = directory / "BlindDispatch.sqlite3"
    Require(path.resolve(strict=True) == path, "redirected dispatch ledger")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT slot,report FROM calls WHERE role=? AND state='complete' ORDER BY slot", (role,)).fetchall()
    Require(len(rows) == 2 and [r[0] for r in rows] == [0,1], "role receipts incomplete")
    return [r[1] for r in rows]


def WriteOnce(path, record):
    text = json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n"
    Require(not path.is_symlink(), "redirected cycle artifact")
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    except FileExistsError:
        Require(path.resolve(strict=True) == path and path.read_text(encoding="utf-8") == text,
                "cycle artifact changed")


def Projections(targets, models):
    from convert import open_document
    result = {}
    for pin,path in sorted(targets.items()):
        raw = Path(path).read_bytes()
        Require(sha256(raw).hexdigest() == pin, "working source changed")
        doc = open_document(raw, source_format="solidworks.sldprt", strict=True,
                            include_brep=False, include_tessellation=False)
        owners = []
        for owner in doc.feature_timeline:
            if owner.attributes.get("native_type") != "Extrusion":
                continue
            dims = Dimensions(raw,owner)
            matches = []
            for model in models:
                try:
                    matches.append(Project(model,owner.attributes,dims))
                except ValueError:
                    continue
            if len(matches) == 1:
                owners.append(dict(owner=owner.id, **matches[0]))
        result[pin] = owners
    return result


def Run(profile, prepared, source_row, store_path, targets):
    budget = profile.get("capture_budget")
    if budget == 0:
        return dict(status="held", reason="zero capture budget", capture_authorized=False)
    try:
        return Cycle(profile, prepared, source_row, store_path, targets)
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, subprocess.SubprocessError) as error:
        return dict(status="held", reason=str(error)[:300], capture_authorized=False)


def Cycle(profile, prepared, source_row, store_path, targets):
    directory = Path(profile["directory"]).absolute()
    Require(directory.resolve(strict=True) == directory, "redirected blind owner directory")
    frozen = Read(directory / "Frozen.json")
    pin = prepared["freeze"]
    Require(frozen.get("freeze_sha256") == pin == digest({k:v for k,v in frozen.items() if k != "freeze_sha256"})
            and frozen["source"] == list(SourceKey(source_row)) and frozen["source_case_sha256"] == digest(source_row[2])
            and frozen["source_plan_sha256"] == sha256(ReadBytes(source_row[0] / "AuthoringPlan.json")).hexdigest(),
            "frozen source changed")
    external = Exposure(store_path)
    valid_tokens = {t for c in frozen["roles"]["validation"] for t in c["tokens"]}
    Require(valid_tokens.isdisjoint(external), "reserved validation case exposed")
    first = Dispatch(profile,prepared,"training")
    if first["status"] == "captured" and first["slot"] == 0:
        return dict(status="progress", stage="training", dispatch=first, capture_authorized=False)
    train_pins = Reports(directory,"training")
    settings = Read(Path(profile["config"]).absolute(), profile["sha256"])
    training = ReadRole(frozen,pin,"training",directory,Path(profile["config"]).absolute().parent / "ProgressCapture",
                        prepared["snapshot"],settings["host_sha256"],{"training":train_pins})
    train_tokens = set().union(*(set(row["tokens"]) for row in training))
    Require(valid_tokens.isdisjoint(train_tokens), "training overlaps validation")
    WriteOnce(directory / "TrainingExposure.json", dict(freeze=pin, reports=train_pins, tokens=sorted(train_tokens)))
    training_exposure = external | train_tokens
    frozen_model = FreezeTraining(profile,prepared,training_exposure)
    model_pin = frozen_model["model_sha256"]
    if first["status"] == "captured":
        return dict(status="progress", stage="training_frozen", dispatch=first, model_sha256=model_pin, capture_authorized=False)
    external = Exposure(store_path)
    Require(valid_tokens.isdisjoint(external), "reserved validation case exposed")
    second = Dispatch(profile,prepared,"validation",model_pin)
    if second["status"] == "captured" and second["slot"] == 0:
        return dict(status="progress", stage="validation", dispatch=second, model_sha256=model_pin, capture_authorized=False)
    validation_pins = Reports(directory,"validation")
    qualification = directory / "Qualification.json"
    attempt = directory / "QualificationAttempt.json"
    if qualification.exists():
        proof = Read(qualification)
        Require(proof["freeze"] == pin and proof["model_sha256"] == model_pin
                and proof["reports"] == {"training":train_pins,"validation":validation_pins}, "qualification changed")
    else:
        Require(not attempt.exists(), "interrupted qualification requires owner recovery")
        marker = dict(freeze=pin,model_sha256=model_pin,reports={"training":train_pins,"validation":validation_pins})
        with attempt.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(marker,stream,sort_keys=True,allow_nan=False)
            stream.write("\n")
        external = Exposure(store_path)
        learned = Consume(directory / "Frozen.json",pin,source_row,directory,
                          Path(profile["config"]).absolute().parent / "ProgressCapture",external | train_tokens,
                          prepared["snapshot"],settings["host_sha256"],{"training":train_pins,"validation":validation_pins})
        Require(Exposure(store_path) == external, "exposure changed during qualification")
        trained = frozen_model["model"]["models"]
        models = [m for m in learned["learning"]["models"] if any(
            all(m[k] == prior[k] for k in ("shape","field","scalar_name","build")) for prior in trained)]
        Require(models, "validation does not match frozen training model")
        proof = dict(freeze=pin,model_sha256=model_pin,reports={"training":train_pins,"validation":validation_pins},
                     models=models,publication=False)
        WriteOnce(qualification,proof)
    Require(proof.get("publication") is False and proof.get("models") and all(
        m.get("status") == "qualified_candidate" and any(
            all(m[k] == prior[k] for k in ("shape","field","scalar_name","build"))
            for prior in frozen_model["model"]["models"]) for m in proof["models"]), "invalid qualification")
    return dict(status="qualified_candidate", models=proof["models"], targets=Projections(targets,proof["models"]),
                publication=False, native_acceptance="not_established", capture_authorized=False)
