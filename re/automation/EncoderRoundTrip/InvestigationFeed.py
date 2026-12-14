import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from EncoderRoundTrip.InvestigationPool import InvestigationPool, authority, directory, fixed
from EncoderRoundTrip.ProgressiveEvidence import authority as progressive_authority
from GapRepair.CatalogueBinding import validate_catalogue
from GapRepair.EvidenceRequests import export_supplement
from GapRepair.FailureReport import write_evidence
from InferenceInputs import checksum, parse_metadata, read_file
from Investigator.Evidence import Evidence
from Investigator.HostHistory import admitted_rosters, historical_intake_catalogue
from Investigator.Progress import lineage
from Investigator.RepairIntake import load_requests
from Investigator.RepairLoop import RepairLoop
from Investigator.Storage import digest, now, read, record
from Processes import process_start
from Supervisor import Busy, lock
import sqlite3


def pinned(binding):
    if set(binding) != {"path", "sha256"}:
        raise ValueError("feeder requires exact private input bindings")
    path = Path(binding["path"]).resolve(strict=True)
    pin = checksum(binding["sha256"])
    raw = read_file(path, 1024 * 1024)
    if digest(raw) != pin:
        raise ValueError("feeder bound input changed")
    return path, pin, parse_metadata(raw)


def load(specification, sha):
    _, _, spec = pinned({"path": str(specification), "sha256": sha})
    if set(spec) != {"admission", "baseline_profile", "progressive_authority", "directory"}:
        raise ValueError("invalid investigation feeder configuration")
    path, pin, _ = pinned(spec["admission"])
    approved = authority(ROOT, path, pin)
    _, _, baseline = pinned(spec["baseline_profile"])
    if baseline["repairs"] != approved["baseline_intake"] or spec["progressive_authority"] != approved["progressive_authority"]:
        raise ValueError("feeder intake or progressive authority differs from its admission")
    intake = load_requests(baseline["repairs"])
    if not intake or not intake["pending"] or intake["profile"] != approved["repair_profile"]:
        raise ValueError("baseline intake changes the approved repair scope")
    for key in ("authorization", "shared_ledger", "model", "effort", "native_root", "native_revision"):
        if baseline[key] != approved[key]:
            raise ValueError("baseline investigator settings differ from the approved feed")
    progress = None
    if spec["progressive_authority"] is not None:
        progress_path, progress_sha, _ = pinned(spec["progressive_authority"])
        value, catalogue = progressive_authority(progress_path, progress_sha)
        for key in ("programme", "native_root", "native_revision", "pins"):
            if value[key] != approved[key]:
                raise ValueError("progressive evidence belongs to another programme")
        progress = (value, progress_sha, catalogue)
    output = directory(spec["directory"])
    for other in (ROOT, Path(approved["programme"]), Path(approved["directory"]), Path(approved["shared_ledger"])):
        if output.is_relative_to(other) or other.is_relative_to(output):
            raise ValueError("feeder output must have separate custody")
    return path, pin, approved, baseline, intake, progress, output


class Feed:
    def __init__(self, path, pin, approved, baseline, intake, progress, output):
        self.output = output
        self.approved, self.baseline, self.intake, self.progress = approved, baseline, intake, progress
        self.pool = InvestigationPool(ROOT, path, pin)
        self.revision = approved["controller_revision"]
        baseline_report, plan = validate_catalogue(intake["catalogue"])
        self.history_rosters = [*admitted_rosters(baseline["catalogues"]),
                                (intake["catalogue"]["sha256"], baseline_report)]
        original = Path(baseline["directory"])
        manifest = original / "Manifest.json"
        self.history_configurations = lineage(original, read(manifest)) if manifest.is_file() else {}
        self.history_sources = {scope: admitted_rosters([*configuration["catalogues"],
                                *historical_intake_catalogue(configuration.get("repairs"))])
                                for scope, configuration in self.history_configurations.items()}
        self.rules = {}
        for entry in intake["pending"]:
            key = read(Path(entry["request"]))["rule"]
            group = read(Path(entry["group"]))
            self.rules[key] = {plan["samples"][case]["feature"] for case in group["cases"]}

    def catalogues(self):
        yield self.intake["catalogue"]
        if self.progress is None:
            return
        value, pin, catalogue = self.progress
        output = Path(value["directory"])
        status = output / "Status.json"
        if not status.is_file():
            return
        snapshot = read(status)
        if snapshot.get("schema") != 1 or snapshot.get("authority_sha256") != pin or any(
            snapshot.get(key) != value[key] for key in ("controller_revision", "native_revision")
        ):
            raise ValueError("progressive catalogue index differs from its admitted authority")
        for row in snapshot["catalogues"]:
            yield row

    def prepare(self, row, work):
        if row["sha256"] != self.intake["catalogue"]["sha256"]:
            value, _, catalogue = self.progress
            path = Path(row["report"]).resolve(strict=True)
            if not path.is_relative_to(Path(value["directory"])) or Path(row["store"]).resolve(strict=True) != catalogue / "Store":
                raise ValueError("progressive report escapes the admitted output or store")
        evidence = Evidence([row], work / "Evidence", holdout_store=Path(self.approved["shared_ledger"]),
                            intake=self.intake, historical_catalogues=self.history_rosters,
                            historical_investigators=self.history_sources, historical_configurations=self.history_configurations)
        is_baseline = row["sha256"] == self.intake["catalogue"]["sha256"]
        features = set().union(*self.rules.values()) if is_baseline else evidence.index.keys()
        for feature in sorted(features & evidence.index.keys()):
            evidence.failures(feature)
        groups = {}
        for gap, (key, group, _, _) in sorted(evidence.groups.items()):
            if key in self.rules:
                groups[key] = gap, group
        if not groups:
            return []
        if is_baseline:
            binding = self.baseline["repairs"]
            intake = self.intake
        else:
            for key, (_, group) in groups.items():
                path = work / "Supplemental" / row["sha256"] / key / "Group.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                write_evidence(path, group)
            settings = work / "RepairProfile.json"
            fixed(settings, self.intake["profile"])
            prior = Path(self.approved["baseline_intake"]["manifest"])
            binding = export_supplement(work, settings, Path(row["report"]), Path(row["store"]),
                                        work / "Intake.json", prior)
            if binding is None:
                return []
            binding.pop("requests")
            intake = load_requests(binding)
        loop = RepairLoop(intake, {"directory": str(work)}, None, evidence, lambda: False)
        ready = []
        for repair, entry in sorted(loop.requests.items()):
            key = read(Path(entry["request"]))["rule"]
            if key not in groups:
                continue
            gap, _ = groups[key]
            result = loop.replay_rejection(repair, gap)
            record(work / "Checks" / (key + ".json"), {
                "status": result["status"], "semantic_evidence_sha256": result.get("semantic_evidence_sha256"),
                "receipt": result.get("evidence_id"),
            })
            if result.get("status") != "guard_observed" or not result.get("validated"):
                continue
            ready.append((repair, key, entry, result, intake))
        return ready

    def submit(self, prepared):
        repair, rule, entry, result, intake = prepared
        question = digest(["property_guard", result["semantic_evidence_sha256"]])
        marker = self.output / "Questions" / question / "Admission.json"
        if marker.is_file():
            info = read(marker)
            if info["pool"] != str(self.pool.folder):
                return "retained_in_prior_pool"
            config = Path(info["profile"])
            fixed(Path(info["configuration"]["repairs"]["manifest"]), info["intake"])
            fixed(config, info["configuration"])
            self.pool.submit(config, info["profile_sha256"], question)
            return "retained"
        work = marker.parent
        work.mkdir(parents=True, exist_ok=True)
        narrowed = {**intake, "pending": [entry]}
        intake_path = work / "Intake.json"
        config = work / "Profile.json"
        objective = (
            "Investigate the newly observed strict Kit property guard for admitted repair "
            + repair + ". Use repair_requests to identify the owning feature and failure_groups "
            "to replay it. Use replay_rejection for the matching gap, read an approved module, "
            "then retry_repair only with affirmative guard and source receipts. Stop if the guard "
            "or source cannot support a bounded repair. Keep unknown fields and explain unresolved work."
        )
        value = {key: self.approved[key] for key in (
            "shared_ledger", "authorization", "model", "effort", "native_root",
            "native_revision", "controller_revision")}
        configuration = {**value, "schema": 1, "host": None, "catalogues": [],
                       "directory": str(self.pool.folder / "Questions" / question),
                       "image": intake["profile"]["image"], "objective": objective,
                       "no_progress_limit": self.baseline["no_progress_limit"],
                       "repairs": {"manifest": str(intake_path), "sha256": digest(narrowed)}}
        info = {"pool": str(self.pool.folder), "profile": str(config),
                "profile_sha256": digest(configuration), "rule": rule,
                "configuration": configuration, "intake": narrowed}
        fixed(marker, info)
        fixed(intake_path, narrowed)
        fixed(config, configuration)
        self.pool.submit(config, info["profile_sha256"], question)
        return "submitted"

    def tick(self, dispatch=True):
        history = self.output / "Reports" / self.revision
        history.mkdir(parents=True, exist_ok=True)
        errors = []
        try:
            for row in self.catalogues():
                try:
                    key = checksum(row["sha256"])
                except (ValueError, KeyError, TypeError):
                    errors.append("invalid_catalogue_descriptor")
                    continue
                report = history / key
                result_path = report / "Outcome.json"
                if result_path.exists():
                    continue
                try:
                    work = self.prepare(row, report)
                    outcomes = [self.submit(item) for item in work]
                    record(result_path, {"status": "evaluated", "questions": outcomes})
                except (Busy, sqlite3.OperationalError):
                    continue
                except (OSError, ValueError, TypeError, KeyError) as error:
                    record(result_path, {"status": "quarantined", "error_class": type(error).__name__})
        except (OSError, ValueError, TypeError, KeyError) as error:
            errors.append(type(error).__name__)
        if dispatch:
            self.start_supervisor()
        record(self.output / "Status.json", {"schema": 1, "checked_at": now(), "errors": errors,
               "controller_revision": self.revision, "pool": self.pool.status()})

    def start_supervisor(self):
        state = self.output / "SupervisorOwner.json"
        existing = read(state) if state.exists() else None
        if existing and existing["identity"] and process_start(existing["pid"], live=True) == existing["identity"]:
            return
        if not any(row["state"] in {"queued", "running"} for row in self.pool.status()["jobs"]):
            return
        log = self.output / "Supervisor.log"
        with log.open("ab") as output:
            child = subprocess.Popen([*self.pool.command(), "--idle-seconds", "30"], cwd=ROOT,
                                     stdout=output, stderr=subprocess.STDOUT,
                                     creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                                     start_new_session=os.name != "nt")
        record(state, {"pid": child.pid, "identity": process_start(child.pid), "started_at": now()})
        return child


def main(argv=None):
    parser = argparse.ArgumentParser(description="Queue independent repairs from newly observed property guards")
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    options = parser.parse_args(argv)
    if options.prepare_only and not options.once:
        parser.error("--prepare-only requires --once")
    arguments = load(options.spec, options.sha256)
    output = arguments[-1]
    output.mkdir(parents=True, exist_ok=True)
    owner = lock(output / "InvestigationFeed.lock")
    try:
        feed = Feed(*arguments)
        while True:
            feed.tick(dispatch=not options.prepare_only)
            if options.once:
                return
            time.sleep(5)
    finally:
        os.close(owner)


if __name__ == "__main__":
    main()
