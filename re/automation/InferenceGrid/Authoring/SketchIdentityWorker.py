import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Acceptance.SketchIdentity.Contract import KKind, KRule, check_request
from Acceptance.SketchIdentity.CreationOrder.Contract import KKind as KAuthorKind, KRule as KAuthorRule, check_request as check_author_request
from Acceptance.SketchIdentity.Verify import verify
from CaptureTools.Catalogue.SolidWorks.RunSolidPhase import RunSolidPhase
from CaptureTools.Catalogue.SolidWorks.SolidRecovery import SolidRecovery
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from InferenceGrid.Authoring.NativeAttempt import MakeNativePath
from InferenceGrid.Authoring.OracleSession import OracleSession
from InferenceInputs import read_json_input, read_input
from InferenceSession import read_session
from Records import digest, read_record
from Sessions import write_private


def run_job(session, host):
    packet, execution = read_session(session)
    job = packet["job"]
    authoring = job["kind"] == KAuthorKind
    if authoring and job["resources"] != ["application:solidworks:catalogue"]:
        raise ValueError("creation-order requires the existing shared native resource")
    registration = Path(__file__).resolve().parents[2] / ("Acceptance/SketchIdentity/CreationOrder/Registration.json" if authoring else "Acceptance/SketchIdentity/Registration.json")
    if job["kind"] != (KAuthorKind if authoring else KKind) or job["rule_version"] != (KAuthorRule if authoring else KRule) or job["max_attempts"] != 1 or job["timeout_seconds"] > 900 or not job["resources"] or set(job["options"]) != {"request_sha256", "registration_sha256"} or job["options"]["registration_sha256"] != hashlib.sha256(registration.read_bytes()).hexdigest():
        raise ValueError("unregistered SketchIdentity admission")
    request = (check_author_request if authoring else check_request)(read_json_input(session, packet["inputs"]["request"]))
    if digest(request) != job["options"]["request_sha256"] or set(packet["inputs"]) != {"request", *(sample["input"] for sample in request.get("samples", []))}:
        raise ValueError("SketchIdentity scheduled input roster differs")
    pins = ReadSolidPins(job["tool_version"])
    configuration = read_record(host)
    if configuration.get("verification_mode") != "fresh_process" or configuration.get("desktop_workers") or configuration.get("routine_queue"):
        raise ValueError("SketchIdentity requires the trusted single fresh-process host")
    seconds = configuration.get("phase_seconds", 600)
    if type(seconds) is not int or not 1 <= seconds <= 600:
        raise ValueError("SketchIdentity phase exceeds the bounded initial dispatch")
    check = OracleSession(session, host, packet, configuration)
    check()
    native_pins = {key: hashlib.sha256(Path(configuration[key]).read_bytes()).hexdigest() for key in ("executable", "interop_assembly")}
    output = MakeNativePath(session, host)
    output.mkdir(parents=True, mode=0o700)
    samples = []
    for index, sample in enumerate(request.get("samples", [])):
        content = read_input(session, packet["inputs"][sample["input"]], 64 * 1024 * 1024)
        if hashlib.sha256(content).hexdigest() != sample["sha256"]:
            raise ValueError("SketchIdentity source differs from discovery selection")
        path = output / ("Input" + str(index) + ".SLDPRT")
        with path.open("xb") as stream:
            stream.write(content)
        samples.append({"role": "discovery", "recipe": sample["recipe"], "path": str(path), "sha256": sample["sha256"]})
    manifest = output / "SketchIdentityRequest.json"
    write_private(manifest, request if authoring else {**request, "samples": samples})
    check()
    ReadSolidPins(job["tool_version"])
    RunSolidPhase(manifest, output, configuration, "sketch-identity")
    check()
    ReadSolidPins(job["tool_version"])
    verified = verify(output, manifest)
    if native_pins != {key: hashlib.sha256(Path(configuration[key]).read_bytes()).hexdigest() for key in ("executable", "interop_assembly")}:
        raise ValueError("native installation changed during identity readback")
    artifacts = {}
    for name in ("SketchIdentity.json", "SketchIdentityRequest.json", "sketch-identity-owner.json", "sketch-identity-native.json", "sketch-identity-startup.json"):
        target = session / "work" / name
        content = (output / name).read_bytes()
        with target.open("xb") as stream:
            stream.write(content)
        artifacts[name] = {"path": name, "sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content)}
    if authoring:
        verified["authored_cad_storage"] = "retained in durable local NativeAttempts; not copied to model artifacts"
        observed = read_record(output / "SketchIdentity.json")
        for sample in observed["results"]:
            sidecar = output / (sample["file"] + ".manifest.json")
            write_private(sidecar, {"schema": "kit-re-corpus-manifest/1", "producer": "vendor-api", "role": "authoring-control",
                "file": sample["file"], "sha256": sample["source_sha256"], "family": "P03CreationOrder",
                "generator": {"script": "re/automation/CaptureTools/Catalogue/SolidWorks/Programs/SketchCreationOrder.cs", "git_commit": job["tool_version"]},
                "application": {"name": "SOLIDWORKS", "build": observed["exact_application_build"]},
                "units": {"length": "m", "angle": "rad"}, "request": request,
                "controls": {"before": observed["healthy_control_before"], "after": observed["healthy_control_after"]},
                "observation": sample, "native_to_archive_bijection": False, "native_acceptance": "not_established"})
    write_private(session / "result.json", {"outcome": "completed", "reason": "recorded independent native identity inventory; correspondence remains unqualified",
        "records": {**verified, "execution": execution, "source_pins": pins, "native_binary_sha256": native_pins}, "artifacts": artifacts})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--host", type=Path, required=True)
    parser.add_argument("session", type=Path)
    args = parser.parse_args()
    try:
        run_job(args.session.resolve(strict=True), args.host.resolve(strict=True))
    except SolidRecovery as error:
        raise SystemExit(error.status) from None
