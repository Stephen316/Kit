import hashlib
import json
from pathlib import Path
import subprocess
import sys


def write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    directory = Path(sys.argv[1])
    directory.mkdir()
    root = Path(__file__).resolve().parents[4]
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    asset = root / "re/solidworks/examples/.SLDPRT/example.SLDPRT"
    sample = {"role": "discovery", "recipe": "P03", "path": str(asset), "sha256": hashlib.sha256(asset.read_bytes()).hexdigest()}
    manifest_hash = write(directory / "SketchIdentityRequest.json", {"role": "discovery", "samples": [sample]})
    ref = {"status": "observed", "token": "PRIVATE_TOKEN_DO_NOT_PUBLISH"}
    point = {"domain": "point", "id": [3, 8], "reference": ref}
    foreign = {"domain": "point", "id": [99, 99], "reference": ref}
    segment = {"domain": "segment", "type": 0, "id": [4, 9], "reference": ref}
    identity = {"schema": "kit-sketch-identity/1", "native_to_archive_bijection": False, "native_acceptance": "not_established",
                "sketches": [{"owner": "PRIVATE_OWNER", "points": [point], "segments": [{"entity": segment, "start": point, "end": point, "endpoint_status": "observed"}],
                              "relations": [{"type": 9, "entity_types": [1, 1], "operands": [point, foreign], "parameter": {"status": "no_display_dimension"}}],
                              "contours": [{"segments": [segment]}], "regions": [], "archive_handle_correspondence": "not_established"}],
                "features": [{"name": "PRIVATE_FEATURE", "type": "ProfileFeature", "reference": ref, "parents": [], "parameters": [], "selected_profile": None}]}
    control = {"native_sha256": "a" * 64, "body_count": 1, "volume_mm3": 1.0, "center_of_mass_mm": [0.0, 0.0, 0.0]}
    report = {"schema": "kit-sketch-identity-observation/1", "manifest_sha256": manifest_hash, "process_id": 7,
              "native_to_archive_bijection": False, "native_acceptance": "not_established", "exact_application_build": "34.4.1",
              "healthy_control_before": control, "healthy_control_after": control, "results": [{"source_sha256": sample["sha256"], "identity": identity}]}
    observation = write(directory / "SketchIdentity.json", report)
    write(directory / "sketch-identity-owner.json", {"pid": 7, "native_exit_code": 0, "owned_process_exit_observed": True, "forced_owned_cleanup": False, "unrelated_processes_preserved": True, "created": 123})
    write(directory / "sketch-identity-native.json", {"pid": 7, "initial_documents": 0, "background_control": True, "normal_exit_requested": True, "cleanup_errors": []})
    write(directory / "sketch-identity-startup.json", {"max_attempts": 1, "attempts": [{"attempt": 1, "ready": True, "pid": 7, "created": 123}]})
    proof = {"source_revision": "fe1ac390845b1b192a026cd4dcf6b73e62f410e2", "source_pins": 305, "original_inputs_unchanged": True, "native_output": str(directory),
             "verification": {"observation_sha256": observation, "samples": 1, "native_inventory_recorded": True, "native_to_archive_bijection": False, "native_acceptance": "not_established"}}
    proof_path = directory / "Proof.json"
    proof_hash = write(proof_path, proof)
    plan = {"role": "discovery", "decoder_root": str(root), "decoder_revision": revision, "runs": [{"parent_proof": str(proof_path), "parent_proof_sha256": proof_hash}]}
    plan_path = directory / "Plan.json"
    write(plan_path, plan)
    output = directory / "Report.json"
    command = [sys.executable, "-B", str(Path(__file__).with_name("Run.py")), "--plan", str(plan_path), "--output", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    assert result.returncode == 0, result.stderr
    contents = output.read_text(encoding="utf-8")
    published = json.loads(contents)
    assert b"\r" not in output.read_bytes()
    assert all(value not in contents for value in ("PRIVATE_", str(root), str(directory), '"id":', '"token":', '"full_name":'))
    assert published["native_to_archive_bijection"] is False
    assert published["runs"][0]["results"][0]["native_counts"]["outside_local_roster_relation_operands"] == 1
    assert published["runs"][0]["results"][0]["native_counts"]["unresolved_relation_operands"] == 2
    assert published["runs"][0]["results"][0]["archive_comparison"]["qualified_links"] == 0
    repeated = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert repeated.returncode == 1 and output.read_text(encoding="utf-8") == contents
    command[-1] = str(directory / "Rejected.json")
    plan["role"] = "heldout"
    write(plan_path, plan)
    rejected = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert rejected.returncode == 1 and not Path(command[-1]).exists()
    plan["role"] = "discovery"
    write(plan_path, plan)
    write(proof_path, dict(proof, source_pins=304))
    rejected = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert rejected.returncode == 1 and not Path(command[-1]).exists()
    print(json.dumps({"status": "passed", "fixture_only": True, "native_launches": 0, "scenarios": 4}))


if __name__ == "__main__":
    main()
