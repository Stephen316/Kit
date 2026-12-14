import re
import sys
from pathlib import Path

from GapRepair.Run import validate_profile
from GapRepair.CatalogueBinding import validate_catalogue
from EncoderRoundTrip.ProgressiveEvidence import authority as progressive_authority, jobs as progressive_jobs
from InferenceInputs import checksum, parse_metadata, read_file
from Investigator.RepairIntake import load_requests
from Investigator.Run import frozen
from Investigator.Storage import digest, read, record
from Ledger import Ledger
from Records import digest as record_digest
from Supervisor import lock
import os


KIND = "research.investigator"
POOL = "resolver"
PROGRAMME_FILES = {"ProgrammeCataloguePlan.json", "Catalogue/AuthoringPlan.json", "Catalogue/AuthoringRun.json"}


def directory(value):
    path = Path(value)
    if not path.is_absolute() or path.resolve() != path or any(
        parent.is_symlink() or parent.is_junction() for parent in (path, *path.parents)
    ):
        raise ValueError("investigation directories must be absolute and locally owned")
    return path


def authority(root, path, pin):
    raw = read_file(Path(path), 1024 * 1024)
    if checksum(pin) != digest(raw):
        raise ValueError("investigation admission bytes changed")
    value = parse_metadata(raw)
    required = {"schema", "scope", "programme", "pins", "native_root", "native_revision",
                "controller_revision", "shared_ledger", "codex_home", "authorization",
                "model", "effort", "repair_profile", "directory", "baseline_intake", "progressive_authority"}
    if set(value) != required or value["schema"] != 1 or value["scope"] != "independent_investigator":
        raise ValueError("invalid independent investigator authority")
    if set(value["pins"]) != PROGRAMME_FILES:
        raise ValueError("independent authority requires original programme and authoring pins")
    programme = directory(value["programme"])
    folder = directory(value["directory"])
    ledger = directory(value["shared_ledger"])
    auth_home = directory(value["codex_home"])
    native = directory(value["native_root"])
    if (folder.is_relative_to(programme) or programme.is_relative_to(folder)
            or folder.is_relative_to(ledger) or ledger.is_relative_to(folder)
            or not ledger.is_dir() or not auth_home.is_dir()):
        raise ValueError("investigation pool must own a separate store")
    plan = None
    for relative, expected in value["pins"].items():
        raw = read_file(programme / relative, 64 * 1024 * 1024)
        if checksum(expected) != digest(raw):
            raise ValueError("investigation programme pin changed")
        if relative == "ProgrammeCataloguePlan.json":
            plan = parse_metadata(raw)
    if plan.get("source_root") != str(native) or plan.get("source_revision") != value["native_revision"]:
        raise ValueError("investigation authority differs from the native programme")
    validate_profile(value["repair_profile"])
    if (value["model"], value["effort"]) not in {("gpt-6.2-sol", "medium"), ("gpt-6.1-terra", "low")}:
        raise ValueError("unsupported investigator model and effort")
    for revision in (value["controller_revision"], value["native_revision"]):
        if not re.fullmatch("[a-f0-9]{40}", revision):
            raise ValueError("investigation requires exact source revisions")
    frozen(root, value["controller_revision"])
    frozen(native, value["native_revision"])
    baseline = load_requests(value["baseline_intake"])
    if not baseline or not baseline["pending"] or baseline["profile"] != value["repair_profile"]:
        raise ValueError("investigation authority requires its exact retained baseline intake")
    progress = value["progressive_authority"]
    if progress is not None:
        progress_context(value)
    return value


def progress_context(value):
    binding = value["progressive_authority"]
    if not isinstance(binding, dict) or set(binding) != {"path", "sha256"}:
        raise ValueError("investigation requires exact progressive authority")
    progress, catalogue = progressive_authority(binding["path"], binding["sha256"])
    for key in ("programme", "native_root", "native_revision", "controller_revision", "pins"):
        if progress[key] != value[key]:
            raise ValueError("progressive authority differs from the admitted programme")
    return progress, catalogue


def verify_progressive(value, binding):
    progress, catalogue = progress_context(value)
    output = Path(progress["directory"])
    report, _ = validate_catalogue(binding)
    completed = output / "Completed" / record_digest(report)
    store = catalogue / "Store"
    if (binding["report"] != str(completed / "CatalogueResult.json")
            or binding["plan"] != str(completed / "AuthoringPlan.json")
            or binding["plan_sha256"] != value["pins"]["Catalogue/AuthoringPlan.json"]
            or binding["store"] != str(store) or not report["samples"]):
        raise ValueError("progressive intake differs from the original authoring plan or store")
    directory(completed)
    _, jobs, _ = progressive_jobs(catalogue)
    for sample, row in report["samples"].items():
        lineage = record_digest([value["pins"]["ProgrammeCataloguePlan.json"], sample])
        expected = ["checkpoint-intake:" + lineage, "checkpoint-decode:" + lineage]
        if ([job["id"] for job in row["jobs"]] != expected or row["native_verified"] is not True
                or any(jobs.get(job["id"]) != job or job["state"] != "completed" for job in row["jobs"])):
            raise ValueError("progressive sample lacks settled original-store receipts")
        pin = checksum(jobs[expected[0]]["result"])
        raw = read_file(store / "objects" / pin[:2] / pin, 16 * 1024 * 1024)
        if digest(raw) != pin:
            raise ValueError("progressive intake result changed")
        custody = parse_metadata(raw)["result"]["records"]["checkpoint_intake"]
        if (custody["programme_pins"] != value["pins"] or custody["sample"] != sample
                or custody["checkpoint_sha256"] != report["checkpoint_sha256"]
                or custody["checkpoint_raw_sha256"] != report["checkpoint_raw_sha256"]):
            raise ValueError("progressive checkpoint custody differs from the admitted programme")


def profile(value, raw, question):
    checksum(question)
    spec = parse_metadata(raw)
    for name in ("shared_ledger", "controller_revision", "native_root", "native_revision", "authorization", "model", "effort"):
        if spec.get(name) != value[name]:
            raise ValueError("investigation profile changes its admitted scope")
    destination = directory(spec["directory"])
    if destination != Path(value["directory"]) / "Questions" / question:
        raise ValueError("investigation profile requires its durable question directory")
    if spec.get("host") is not None or any(key in spec for key in ("host_sha256", "loader")):
        raise ValueError("independent investigator cannot launch CAD or renew loader allowance")
    if spec.get("catalogues") != []:
        raise ValueError("independent investigator only accepts its admitted intake catalogue")
    intake = load_requests(spec.get("repairs"))
    if intake is None or not intake["pending"] or intake["profile"] != value["repair_profile"]:
        raise ValueError("investigation requires an active intake with its admitted repair profile and consent")
    if spec.get("image") != value["repair_profile"]["image"]:
        raise ValueError("investigation qualification image differs from its authority")
    baseline = load_requests(value["baseline_intake"])
    if intake["reservations"] != baseline["reservations"]:
        raise ValueError("investigation cannot change its admitted baseline reservations")
    if intake["catalogue"] == baseline["catalogue"]:
        if any(entry not in baseline["pending"] for entry in intake["pending"]):
            raise ValueError("investigation request is outside the admitted retained baseline")
    else:
        if value["progressive_authority"] is None or any(
            entry.get("supplement", {}).get("sha256") != value["baseline_intake"]["sha256"]
            for entry in intake["pending"]
        ):
            raise ValueError("supplement must descend from the exact admitted baseline intake")
        verify_progressive(value, intake["catalogue"])
    return destination


def fixed(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError("investigation pool configuration changed")
    else:
        record(path, value)


class InvestigationPool:
    def __init__(self, root, admission_path, admission_sha):
        self.root = directory(root)
        self.admission_path = Path(admission_path).resolve(strict=True)
        self.admission_sha = checksum(admission_sha)
        value = authority(self.root, self.admission_path, self.admission_sha)
        self.folder = Path(value["directory"])
        self.store = self.folder / "Store"
        self.config = self.folder / "Supervisor.json"
        self.folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        owner = lock(self.folder / "InvestigationPool.lock")
        try:
            registry = self.folder / "Registry.json"
            schema = self.folder / "ResultSchema.json"
            fixed(schema, {"type": "object", "required": ["status"], "properties": {"status": {"type": "string"}}})
            fixed(registry, {"runners": {KIND: {"pool": POOL, "result_schema": str(schema),
                "initial_peak_memory_mib": 256, "max_memory_mib": 1024,
                "argv": [sys.executable, "-B", str(self.root / "re/automation/EncoderRoundTrip/InvestigationWorker.py"),
                         str(self.admission_path), self.admission_sha, "{session}"]}}})
            fixed(self.config, {"controller": {"adapter": "a03", "store": str(self.store)},
                "registry": str(registry), "state": str(self.folder / "SupervisorState"),
                "pools": {POOL: {"max_sessions": 2}}, "reserved_memory_mib": 6144, "reserved_cpus": 2,
                "worker": "supervisor:investigation", "adaptive_limits": True})
            with Ledger(self.store, create=True, max_running=2):
                pass
        finally:
            os.close(owner)

    def submit(self, profile_path, profile_sha, semantic_question_key):
        value = authority(self.root, self.admission_path, self.admission_sha)
        raw = read_file(Path(profile_path), 1024 * 1024)
        if checksum(profile_sha) != digest(raw):
            raise ValueError("submitted investigation profile changed")
        destination = profile(value, raw, semantic_question_key)
        job = "investigation:" + semantic_question_key
        binding = "investigation-profile:" + profile_sha
        owner = lock(self.folder / "InvestigationPool.lock")
        try:
            fixed(self.folder / "Admissions" / (semantic_question_key + ".json"),
                  {"profile_sha256": profile_sha, "admission_sha256": self.admission_sha})
            with Ledger(self.store) as ledger:
                row = ledger.db.execute("SELECT id FROM jobs WHERE id=?", (job,)).fetchone()
                if row is None:
                    bound = ledger.bind(binding, Path(profile_path))["sha256"]
                    if bound != profile_sha:
                        raise ValueError("investigation profile changed while binding")
                    ledger.submit_many([{"id": job, "kind": KIND, "tool_version": value["controller_revision"],
                        "rule_version": "independent-investigator@1", "inputs": {"profile": binding},
                        "options": {"question": semantic_question_key, "admission_sha256": self.admission_sha},
                        "timeout_seconds": 7200, "lease_seconds": 60, "max_attempts": 2}])
                return {"job": ledger.status(job)["jobs"][0], "directory": str(destination)}
        finally:
            os.close(owner)

    def status(self):
        with Ledger(self.store) as ledger:
            status = ledger.status()
            cursor = status["next_after"]
            while cursor is not None:
                page = ledger.status(after=cursor)
                status["jobs"].extend(page["jobs"])
                cursor = page["next_after"]
            return {**status, "next_after": None}

    def command(self):
        return [sys.executable, "-B", str(self.root / "re/automation/Supervisor.py"),
                "--config", str(self.config), "run"]
