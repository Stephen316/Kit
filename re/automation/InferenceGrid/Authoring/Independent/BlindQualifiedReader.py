# SPDX-License-Identifier: MIT
"""Revalidate and provisionally publish frozen blind depth candidates."""
import json
from hashlib import sha256
from pathlib import Path

from BlindControlResume import Consume
from BlindCycle import Exposure, Projections, Reports, WriteOnce
from BlindDispatch import Model
from BlindRestart import Discover
from OperationFields import Require
from ProgressCapture import Read
from Records import digest


def Verify(profile, prepared, source_row, store_path, model_pin, cycle_pin):
    directory = Path(profile["directory"]).absolute()
    Require(directory.resolve(strict=True) == directory, "redirected blind owner directory")
    recovered = Discover(profile,prepared["snapshot"],source_row)
    Require(recovered.get("prepared") == prepared and recovered["charged"] == 4
            and recovered["claims"] == 4 and not recovered["interrupted"], "incomplete frozen owner evidence")
    reports = {role:Reports(directory,role) for role in ("training", "validation")}
    frozen = Read(directory / "Frozen.json")
    model = Model(directory / "TrainingModel.json",model_pin,prepared,reports["training"],frozen["shape"])
    cycle = Read(directory / "Qualification.json",cycle_pin)
    Require(cycle["freeze"] == prepared["freeze"] and cycle["model_sha256"] == model_pin
            and cycle["reports"] == reports and cycle["publication"] is False, "cycle proof differs")
    training = Read(directory / "TrainingExposure.json")
    Require(training["freeze"] == prepared["freeze"] and training["reports"] == reports["training"]
            and isinstance(training["tokens"],list) and len(set(training["tokens"])) == len(training["tokens"]),
            "training exposure ledger differs")
    external = Exposure(store_path)
    settings = Read(Path(profile["config"]).absolute(),profile["sha256"])
    learning = Consume(directory / "Frozen.json",prepared["freeze"],source_row,directory,
                       Path(profile["config"]).absolute().parent / "ProgressCapture",
                       external | set(training["tokens"]),prepared["snapshot"],settings["host_sha256"],reports)
    Require(Exposure(store_path) == external, "exposure changed during qualification")
    verified = learning["learning"]
    observed_tokens = sorted({t for case in verified["training"] for t in case["tokens"]})
    Require(observed_tokens == sorted(training["tokens"]), "training exposure changed")
    models = [m for m in verified["models"] if any(
        all(m[k] == prior[k] for k in ("shape","field","scalar_name","build")) for prior in model["models"])]
    Require(models and models == cycle["models"], "qualified model differs from frozen training proof")
    sources = sorted({token.removeprefix("archive:") for role in ("training", "validation")
                      for case in verified[role] for token in case["tokens"] if token.startswith("archive:")})
    return dict(version=1, freeze=prepared["freeze"], revision=prepared["revision"], build=prepared["build"],
                snapshot=prepared["snapshot"], model_sha256=model_pin, cycle_sha256=cycle_pin,
                reports=reports, learning_sha256=digest(learning), control_sources=sources,
                models=models, publication="provisional", native_acceptance="not_established")


def Qualify(profile, prepared, source_row, store_path, model_pin, cycle_pin):
    proof = Verify(profile,prepared,source_row,store_path,model_pin,cycle_pin)
    path = Path(profile["directory"]).absolute() / "BlindQualified.json"
    WriteOnce(path,proof)
    raw = Read(path)
    Require(raw == proof, "provisional proof changed")
    return dict(path=str(path), sha256=sha256(path.read_bytes()).hexdigest(), status="provisional",
                publication="provisional", native_acceptance="not_established")


def ReadQualified(profile, prepared, source_row, store_path, model_pin, cycle_pin, proof_pin, targets, target_builds):
    Require(set(targets) == set(target_builds) and all(
        target_builds[pin] == prepared["build"] for pin in targets),
        "working source build differs from controls or lacks attestation")
    path = Path(profile["directory"]).absolute() / "BlindQualified.json"
    proof = Read(path,proof_pin)
    Require(proof == Verify(profile,prepared,source_row,store_path,model_pin,cycle_pin),
            "provisional proof no longer verifies")
    Require(not set(targets).intersection(proof["control_sources"]), "working source overlaps controls")
    return dict(status="provisional", freeze=prepared["freeze"], proof_sha256=proof_pin,
                targets=Projections(targets,proof["models"]), publication="provisional",
                native_acceptance="not_established")
