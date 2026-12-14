import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import CatalogueCheckpoints
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CatalogueReplay import capture_inputs, choose_cases
from CheckpointEvidence import PIN_FILES, native_source_pins, publish
from GapRepair.CatalogueBinding import validate_catalogue
from InferenceGrid.Resume import BindGrid
from InferenceSession import check_session
from Ledger import Ledger
from Records import digest, read_record
from Sessions import write_private


def pin(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shape(case):
    width, height, depth = (case["parameters"][key] for key in ("width_mm", "height_mm", "depth_mm"))
    basis = case["options"]["basis"]
    z = depth * case["options"]["direction"] / 2
    center = [z, width / 2, height / 2] if basis == "YZ" else [width / 2, height / 2, z]
    return {
        "body_count": 1, "center_of_mass_mm": center, "volume_mm3": width * height * depth,
        "open_status": {"errors": 0, "warnings": 0},
        "sketches": [{"name": "Fixture sketch", "fully_defined": True,
                      "support_name": "Right Plane" if basis == "YZ" else "Front Plane",
                      "support_type": 4}],
        "feature_tree": [{"name": "Fixture measured feature", "suppressed": False, "error_code": 0, "warning": False,
                          "dimensions": [{"name": key, "system_value": value / 1000}
                                         for key, value in case["parameters"].items()]}],
    }


def seal_fixture(catalogue, case, host, execution, revision, *, seal_checkpoint=True):
    capture = catalogue / "NativeAttempts/first-fixture/Capture"
    output = capture / "Case"
    corpus = ROOT / "re/automation/PairedCaptures/P03/solidworks-db1390476325"
    recipe = output / "P03"
    shutil.copytree(corpus, recipe)
    configuration = output / "ConfiguredCase.json"
    write_private(configuration, case)
    manifest = capture / "DesktopGroup0.json"
    write_private(manifest, {"schema": 1, "cases": [{"configuration": str(configuration), "output": str(output)}]})
    stock = ROOT / "re/solidworks/examples/.SLDPRT/example.SLDPRT"
    healthy = {"native_sha256": pin(stock), "body_count": 1, "volume_mm3": 1, "center_of_mass_mm": [0, 0, 0]}
    archives = read_record(recipe / "receipt.json")["native_files"]
    baseline = shape(case)
    reopened = {row["file"]: baseline for row in archives}
    edits, variants = [], []
    for row in archives:
        filename = row["file"]
        if "-edit-" in filename:
            parameter = filename.split("-edit-", 1)[1].split("-", 1)[0]
            edited = shape({**case, "parameters": {**case["parameters"], parameter: case["parameters"][parameter] * 1.1}})
            reopened[filename] = edited
            edits.append({"parameter": parameter, "edited": edited, "restored": baseline, "saved_file": filename})
        elif "-baseline-" not in filename:
            name = filename.removeprefix("P03-solidworks-").removesuffix(".SLDPRT")
            options = {**case["options"]}
            if name == "plane-yz":
                options["basis"] = "YZ"
            if name == "direction-negative":
                options["direction"] = -1
            reopened[filename] = shape({**case, "options": options})
            variants.append({"variant": name, "reading": reopened[filename]})
    observations = {
        "healthy_control_before": healthy, "healthy_control_after": healthy, "baseline": baseline,
        "fresh_reopen": {"measurements": baseline}, "unchanged_rebuild": baseline,
        "edits": edits, "variants": variants, "reopened_files": reopened,
    }
    measurement = recipe / "measurements.json"
    write_private(measurement, {
        "verification_mode": "fresh_process", "configuration_sha256": pin(configuration),
        "configured_case": case, "errors": [], "authoring_process_id": 1001, "reopen_process_id": 1002,
        "observations": observations, "saves": archives, "protocol_fixture": True,
    })
    write_private(recipe / "receipt.json", {
        "recipe_id": "P03", "errors": 0, "measurement_receipt_sha256": pin(measurement),
        "configuration_sha256": pin(configuration), "native_files": archives,
    })
    write_private(recipe / "first.json", {"protocol_fixture": True})
    for pid, phase in enumerate(("first", "second"), 1001):
        write_private(output / (phase + "-owner.json"), {
            "pid": pid, "created": pid, "manifest_sha256": pin(manifest), "owned_process_exit_observed": True,
        })
        write_private(output / (phase + "-native.json"), {
            "pid": pid, "initial_documents": 0, "background_control": True,
            "normal_exit_requested": True, "cleanup_errors": [],
            "healthy_control_before": healthy, "healthy_control_after": healthy,
            "retained_documents": [{"path": str(stock), "sha256": pin(stock)},
                                   *[{"path": str(recipe / row["file"]), "sha256": row["sha256"]} for row in archives]],
        })
    archive = recipe / archives[0]["file"]
    if not seal_checkpoint:
        return None, archive
    checkpoints = CatalogueCheckpoints(catalogue, execution, host, native_source_pins(ROOT, revision))
    checkpoints.load([case])
    checkpoints.seal(SimpleNamespace(path=manifest))
    return next(checkpoints.directory.glob("*.json")), archive


def run_decoder(store, job, session):
    (session / "inputs").mkdir(parents=True)
    (session / "work").mkdir()
    with Ledger(store) as ledger:
        ledger.pool("fixture:decoders", ["catalogue.decode"])
        claim = ledger.claim("fixture:decoder", "fixture:decoders")
        assert claim["job"]["id"] == job
        snapshot = claim["snapshot"]
        inputs = {}
        for role, descriptor in snapshot["inputs"].items():
            path = "inputs/" + descriptor["sha256"]
            shutil.copyfile(ledger.objects.path(descriptor["sha256"]), session / path)
            inputs[role] = {**descriptor, "path": path}
    packet = {
        "session_version": 1, "work": "work", "result": "result.json", "job": claim["job"],
        "generation": claim["generation"], "attempt": claim["attempt"], "fingerprint": claim["fingerprint"],
        "dependencies": snapshot["dependencies"], "inputs": inputs,
    }
    write_private(session / "job.json", packet)
    subprocess.run([sys.executable, "-B", str(ROOT / "re/automation/InferenceGrid/Authoring/DecodeWorker.py"),
                    str(session)], check=True, timeout=100)
    result = read_record(session / "result.json")
    assert result["outcome"] == "completed" and result["records"]["samples"]
    assert all(row["native_acceptance"] == "not_established" for row in result["records"]["samples"])


def assert_refused(programme, pins, checkpoint, output):
    try:
        publish(programme, ROOT, pins, checkpoint, output)
    except ValueError:
        return
    raise RuntimeError("unqualified checkpoint entered the decoder queue")


def exercise(work, prepare_only=False):
    revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    programme = work / "Programme"
    catalogue = programme / "Catalogue"
    state_path = catalogue / "State"
    session = state_path / "sessions/first-fixture"
    (session / "inputs").mkdir(parents=True)
    case = ValidateSolid({"recipe": "P03"})
    sample = "solidworks:" + digest(case)[:16]
    store = catalogue / "Store"
    host = {"executable": sys.executable, "interop_assembly": sys.executable,
            "verification_mode": "fresh_process", "desktop_workers": 2}
    host_path = catalogue / "SolidWorksHost.json"
    write_private(host_path, host)
    config = catalogue / "Supervisor.json"
    write_private(config, {"state": str(state_path)})
    plan = {"source_revision": revision, "inputs_sha256": digest(case),
            "samples": {sample: {"application": "solidworks", "feature": "fixture",
                                 "case": {"id": sample.split(":")[1], **case}}}}
    write_private(catalogue / "AuthoringPlan.json", plan)
    write_private(catalogue / "AuthoringRun.json", {"config": str(config), "plan_sha256": digest(plan),
                    "runtime_pins": {str(config): digest(read_record(config)), str(host_path): digest(host)}})
    write_private(programme / "ProgrammeCataloguePlan.json", {"source_root": str(ROOT),
                  "source_revision": revision, "arguments": ["--capture-mode", "discovery"]})
    pins = {name: pin(programme / name) for name in PIN_FILES}
    cases = {"schema_version": 1, "samples": [{"sample": sample, "case": case}]}
    original = "fixture:original"
    with Ledger(store, create=True) as ledger:
        bound = ledger.objects.put_record(cases)
        BindGrid(ledger, "fixture:cases", bound)
        ledger.submit_many([{"id": original, "kind": "capture.catalogue.solidworks.batch",
                             "rule_version": "fixture@1", "tool_version": revision,
                             "inputs": {"cases": "fixture:cases"}, "options": {"cases_sha256": digest(cases)},
                             "lease_seconds": 300, "timeout_seconds": 600}])
        claim = ledger.claim("fixture:native-owner")
        raw = ledger.objects.path(bound).read_bytes()
        original_job = ledger.status(original)["jobs"][0]
    (session / "inputs" / bound).write_bytes(raw)
    packet = {"session_version": 1, "work": "work", "result": "result.json", "job": claim["job"],
              "generation": claim["generation"], "attempt": claim["attempt"], "fingerprint": claim["fingerprint"],
              "dependencies": {}, "inputs": {"cases": {"binding": "fixture:cases", "sha256": bound,
                                                        "path": "inputs/" + bound}}}
    write_private(session / "job.json", packet)
    _, execution = check_session(packet)
    checkpoint, archive = seal_fixture(catalogue, case, host, execution, revision)
    if prepare_only:
        return claim
    output = work / "Published"
    result = publish(programme, ROOT, pins, checkpoint, output)
    report, admitted = validate_catalogue(result["catalogue"])
    assert admitted == plan
    selected, = choose_cases(report, [sample])
    capture_inputs(selected, store)
    assert selected[1]["attempts"] == 1 and selected[2]["state"] == "queued"
    replay = publish(programme, ROOT, pins, checkpoint, output)
    assert replay == result
    run_decoder(store, selected[2]["id"], work / "Decoder")
    sealed = read_record(checkpoint)
    unsealed = checkpoint.with_name("PendingGroup.json")
    write_private(unsealed, sealed)
    assert_refused(programme, pins, unsealed, output)
    exhausted = {**sealed, "exhausted": "fixture rejected before successful reopen"}
    failed = checkpoint.with_name(digest(exhausted) + ".json")
    write_private(failed, exhausted)
    assert_refused(programme, pins, failed, output)
    raw = archive.read_bytes()
    archive.write_bytes(raw + b"changed")
    assert_refused(programme, pins, checkpoint, output)
    archive.write_bytes(raw)
    with Ledger(store) as ledger:
        assert ledger.status(original)["jobs"][0] == original_job
        assert ledger.status(selected[1]["id"])["jobs"][0] == selected[1]
    write_private(work / "Proof.json", {
        "status": "passed", "original_batch_running": True, "supplemental_decoder_runnable": True,
        "existing_decoder_process_completed": True,
        "existing_capture_inputs_verified": True, "unchanged_original_job": True,
        "no_duplicate_intake_attempt": True, "mutated_archive_rejected": True, "native_cad_launches": 0,
        "unsealed_and_exhausted_groups_rejected": True,
    })


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    root.mkdir()
    exercise(root)
