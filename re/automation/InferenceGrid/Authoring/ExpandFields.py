# SPDX-License-Identifier: MIT
"""Drive the existing offline field roster and paired replay under one supervisor."""
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from OperationFields import Require
from Records import digest
from RetainedCycle import ROOT, Clean, Publish, ReadBytes


def Pinned(path, pin):
    raw = ReadBytes(path)
    Require(sha256(raw).hexdigest() == pin, "changed field input " + str(path))
    return json.loads(raw)


def Expand(settings, output, children, attempts, cohort):
    options = settings["field_expansion"]
    revision = settings["revision"]
    if "independent_cohort" in settings:
        Require(not options, "automatic expansion takes its proof from this cohort")
        if cohort.get("state") in ("running", "starting", "waiting for native owner"):
            return dict(state="running", summary="waiting for independent verification")
        Require(cohort.get("qualified"), "no qualified rules available")
        spec = settings["independent_cohort"]
        policy = Pinned(Path(spec["config"]), spec["sha256"])
        path = Path(spec["output"]) / "Validation.json"
        Require(str(path) == cohort["detail"], "unexpected validation path")
        store = Path(policy["store"])
        Require(store.name == "Exposure.sqlite3", "unexpected exposure ledger")
        options = dict(validation=str(path), validation_sha256=cohort["validation_sha256"],
                       store=str(store.parent), baseline=policy["baseline"])
    required = {"validation", "validation_sha256", "store", "baseline"}
    Require(set(options) in (required, required | {"coverage","coverage_sha256"}), "incomplete field expansion settings")
    proof = Path(options["validation"]).resolve(strict=True)
    validation = Pinned(proof, options["validation_sha256"])
    baseline = options["baseline"]
    Require(validation["baseline"] == baseline and validation["qualified"], "no qualified rules at this baseline")
    store = Path(options["store"]).resolve(strict=True)
    token = digest(dict(settings=settings, options=options))
    home = output / ("Expansion-" + token)
    tools = Path(__file__).parent / "Independent"
    common = ["--revision", revision, "--store", store, "--validation", proof]

    def Stage(name, command, target):
        marker = digest(dict(token=token, command=list(map(str, command))))
        child = children.get(name)
        if child is None:
            Require(attempts.get(name) != marker and not target.exists(), "inspect previous " + name)
            Clean(ROOT, revision)
            attempts[name] = marker
            Publish(output / "Attempts.json", attempts)
            with (output / (name + ".log")).open("ab") as log:
                children[name] = subprocess.Popen([sys.executable, "-B", *command], cwd=ROOT,
                    stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            return False
        Require(attempts[name] == marker, "changed expansion request")
        if child.poll() is None:
            return False
        Require(child.returncode in (0,3) and target.is_file(), name + " failed or incomplete")
        return True

    if "coverage" in options:
        coverage = Path(options["coverage"]).resolve(strict=True)
        binding = options["coverage_sha256"]
    else:
        coverage = home / "Coverage.json"
        if not Stage("field_roster", [tools / "FieldRoster.py", *common, "--supervisor", ROOT,
                "--supervisor-revision", revision, "--validation-sha256", options["validation_sha256"],
                "--baseline", baseline, "--output", home], coverage):
            return dict(state="running", summary="checking one retained source per qualified rule")
        binding = sha256(ReadBytes(coverage)).hexdigest()
    roster = Pinned(coverage, binding)
    Require(roster["validation_sha256"] == options["validation_sha256"] and roster["baseline"] == baseline
            and not roster["held"] and not roster["all_saves"], "incomplete or unrelated field roster")
    result = output / ("Paired-" + token + ".json")
    if not Stage("field_batch", [tools / "FieldBatch.py", *common, "--coverage", coverage,
            "--coverage-sha256", binding, "--output", result], result):
        return dict(state="running", summary="comparing retained saves with paired readers")
    raw = ReadBytes(result)
    report = json.loads(raw)
    Require(report["revision"] == revision and report["baseline"] == baseline
            and report["coverage_sha256"] == binding and report["portable_complete"] is False
            and report["native_acceptance"] == "not_established"
            and report["unqualified"] == sorted(validation["held"])
            and {r["slot"] for r in report["matched"]} == set(validation["qualified"]), "incomplete paired replay")
    Clean(ROOT, revision)
    held = len(report["held"])
    pending = len(report["unqualified"])
    return dict(state="held" if held or pending else "research", detail=str(result),
        sha256=sha256(raw).hexdigest(), coverage=str(coverage), coverage_sha256=binding,
        summary=f"{len(report['matched'])} matched saves, {held} held saves, {pending} unqualified rules")

