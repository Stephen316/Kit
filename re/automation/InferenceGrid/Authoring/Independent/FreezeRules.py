# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
import json
from pathlib import Path
import sys

from CaseEvidence import ControlTokens
from CycleContext import Load
from OperationFields import Require
from ReplayRetained import Candidates, ReadBytes
from ResearchRules import Index
from RetainedCycle import Checkpoints, Clean
from RuleRoster import RuleRoster
from TrainingTokens import TrainingTokens


# every consulted input is pinned so mutable rosters cannot change the freeze
def Pinned(path, pins):
    path = path.resolve(strict=True)
    raw = ReadBytes(path)
    pins[str(path)] = sha256(raw).hexdigest()
    return json.loads(raw)


# worker exposure includes planned cases and external experiments even when they failed
def WorkerExposure(config, worker, settings, pins, cache):
    spec = settings["workers"][worker]
    worker_config = Pinned(config.parent / spec["config"], pins)
    Require(pins[str((config.parent / spec["config"]).resolve())] == spec["config_sha256"],
            "worker configuration changed")
    Clean(Path(spec["root"]), spec["revision"])
    guard = config.parent
    snapshot = Pinned(guard / "Status.json", pins)
    fields = Pinned(guard / "FieldCycle.json", pins)
    tokens = set()
    for cohort in snapshot["cohorts"]:
        path = Path(cohort["run"]) / "AuthoringPlan.json"
        plan = Pinned(path, pins)
        Require(pins[str(path.resolve())] == cohort["hashes"]["AuthoringPlan.json"], "changed authoring plan")
        for sample in plan["samples"].values():
            if sample["application"] == "solidworks":
                tokens.update(ControlTokens(sample["case"]))
    groups, _, sources = Candidates(snapshot, None)
    for cohort in snapshot["cohorts"]:
        path = Path(cohort["run"]) / "CatalogueResult.json"
        if path.exists():
            Pinned(path, pins)
            Require(pins[str(path.resolve())] == sources[path.parent.name], "catalogue changed during freeze")
    for rows in groups.values():
        for row in rows:
            identity = tuple(job["result"] for job in row[3]["jobs"]) + (row[1],)
            if identity not in cache:
                run = str(row[0])
                if run not in cache:
                    cache[run] = Checkpoints(row[0])
                cache[identity] = TrainingTokens(row, cache[run])
                if sum(isinstance(k, tuple) for k in cache) % 100 == 0:
                    print(f"inventoried {sum(isinstance(k, tuple) for k in cache)} native cases",
                          file=sys.stderr, flush=True)
            tokens.update(cache[identity])
    roots = {Path(fields["output"]), Path(worker_config["output"])}
    for key in ("prior_challenges", "experiments"):
        if key in worker_config:
            roots.add(Path(worker_config[key]))
    roots.update(Path(p) for p in worker_config.get("controls", []))
    roots.update(Path(p).parent for p in worker_config.get("inputs", {}).values())
    return tokens, roots


# challenge reports remain exposure even when no rule accepted their measurements
def ReportExposure(roots, pins):
    from convert.adapters.solidworks import SldprtArchive

    tokens, manifests = set(), {}
    for root in sorted(roots):
        Require(root.is_dir(), "missing worker exposure directory")
        paths = sorted(root.rglob("Report.json"))
        manifests[str(root)] = [str(p.resolve(strict=True)) for p in paths]
        for path in paths:
            report = Pinned(path, pins)
            Require("case" in report, "unclassified worker report exposure")
            tokens.update(ControlTokens(report["case"]))
            for archive in report.get("archives", []):
                source = Path(archive["path"]).resolve(strict=True)
                raw = ReadBytes(source)
                Require(sha256(raw).hexdigest() == archive["sha256"], "changed exposed archive")
                tokens.add("archive:" + archive["sha256"])
                streams = SldprtArchive.from_bytes(raw).streams
                if "Contents/Config-0-ResolvedFeatures" in streams:
                    tokens.add("resolved:" + sha256(streams["Contents/Config-0-ResolvedFeatures"]).hexdigest())
    return tokens, manifests


# legacy holdout counts never establish an independent baseline on their own
def FreezeRules(config, store):
    config = config.resolve(strict=True)
    pins = {}
    gate = {str(p.resolve(strict=True)): sha256(ReadBytes(p)).hexdigest()
            for p in Path(__file__).parent.glob("*.py")}
    automation = Path(__file__).resolve().parents[3]
    dependencies = [*(automation / "CaptureTools/Catalogue").rglob("*.py"),
                    *(automation / "NativeAcceptance").glob("*.py"),
                    *Path(__file__).parent.parent.glob("*.py"),
                    automation / "FeatureRecipeSpecs.json", automation / "Records.py"]
    gate.update({str(p.resolve(strict=True)): sha256(ReadBytes(p)).hexdigest()
                 for p in dependencies})
    selection = Pinned(config, pins)
    supervisor = Path(selection["supervisor"]).resolve(strict=True)
    settings = Pinned(supervisor, pins)
    registry = Index(settings, supervisor.parent)
    workers = {r["worker"] for r in registry["rules"].values()}
    Require(workers and set(selection["exposure_roots"]) == workers,
            "every registered worker needs an exposure roster")
    fields = RuleRoster(settings, registry)
    runner = Path(selection["runner"]).resolve(strict=True)
    Clean(runner, settings["revision"])
    for name, spec in settings["workers"].items():
        for key in ("progress", "parent"):
            if key in spec and Path(spec[key]).exists():
                Pinned(Path(spec[key]), pins)
        folder = Path(spec["receipts"])
        if name in workers and folder.is_dir():
            for path in folder.glob("*.json"):
                Pinned(path, pins)
    reader = None
    for worker in workers:
        worker_config = Load(supervisor.parent / settings["workers"][worker]["config"])
        root = Path(worker_config["reader"]).resolve(strict=True)
        Require(reader is None or reader == root, "independent verification requires one pinned sdk")
        reader = root
        Clean(root, worker_config["pins"]["reader"])
    Require(reader is not None, "no learned rules to freeze")
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "wrong verifier sdk")
    exposures, held, cache, manifests = {}, {}, {}, {}
    for worker in sorted(workers):
        print("freezing exposure: " + worker, file=sys.stderr, flush=True)
        try:
            tokens, roots = WorkerExposure(supervisor, worker, settings, pins, cache)
            roots.update(Path(p).resolve(strict=True) for p in selection["exposure_roots"][worker])
            report_tokens, reports = ReportExposure(roots, pins)
            tokens.update(report_tokens)
            manifests.update(reports)
            exposures[worker] = sorted(tokens)
            print(f"frozen {worker}: {len(tokens)} identities", file=sys.stderr, flush=True)
        except (OSError, ValueError, KeyError, TypeError) as error:
            held[worker] = "incomplete worker exposure: " + str(error)
    record = dict(control_exposure_version=2, registry=registry, fields=fields, gate=gate,
                  supervisor=str(supervisor), runner=str(runner),
                  reader=str(reader), reader_revision=worker_config["pins"]["reader"],
                  manifests=manifests, pins=pins, held=held,
                  exposures={worker: dict(count=len(tokens), sha256=sha256(
                      json.dumps(tokens, separators=(",", ":")).encode("utf-8")).hexdigest())
                      for worker, tokens in exposures.items()}, native_acceptance="not_established")
    Require(Index(settings, supervisor.parent) == registry, "registry changed during freeze")
    for path, expected in (pins | gate).items():
        Require(sha256(ReadBytes(Path(path))).hexdigest() == expected, "freeze input changed")
    baseline = store.Freeze(record, exposures)
    return dict(baseline=baseline, rules=registry["rules"], held=held, status="held",
                reason="new disjoint native validation cases required", native_acceptance="not_established")
