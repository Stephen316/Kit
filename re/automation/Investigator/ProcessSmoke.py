import json
import os
import subprocess
import sys
import shutil
import time
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory


def command(args, cwd, env=None, expected=0):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=180)
    if result.returncode != expected:
        raise RuntimeError(f"process boundary failed {args[0]}: {result.stderr[-2000:]}")
    return result.stdout


def exercise(root, work):
    fixture = work / "Source"
    fixture.mkdir()
    raw = subprocess.check_output(["git", "-C", str(root), "archive", "HEAD", "--", "src", "Cli", "re/automation",
                                   "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json"])
    import io
    import tarfile
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        archive.extractall(fixture, filter="data")
    shutil.copytree(root / "re/automation", fixture / "re/automation")
    catalogue = Path("re/solidworks/PlannerCatalog/Sources/FeaturePlan.json")
    (fixture / catalogue).parent.mkdir(parents=True)
    shutil.copyfile(root / catalogue, fixture / catalogue)
    helper = Path("re/solidworks/CatalogueEvidence/OfflineReplayFixture.py")
    (fixture / helper).parent.mkdir(parents=True)
    shutil.copyfile(root / helper, fixture / helper)
    source = fixture / "src/convert/adapters/solidworks/InvestigatorFixture.py"
    adapter_source = fixture / "re/automation/LoaderEvidence"
    adapter_source.mkdir(exist_ok=True)
    (adapter_source / "Query.py").write_text("def main():\n    return 2\n")
    (adapter_source / "Identity.py").write_text("Fixture = True\n")
    secret = "ghp_" + "s" * 32
    source.write_text('Value = 1\nPrivate = "C:/Users/Example/private"\nToken = "' + secret + '"\nif Value:\n    Value = Value\nelse:\n    Value = 0\n')
    command(["git", "init", "-q", "-b", "fixture"], fixture)
    command(["git", "add", "."], fixture)
    command(["git", "-c", "user.name=Process", "-c", "user.email=process@example.invalid", "commit", "-qm", "fixture"], fixture)
    revision = command(["git", "rev-parse", "HEAD"], fixture).strip()
    native_root = work / "NativePinned"
    command(["git", "clone", "--shared", "--quiet", str(fixture), str(native_root)], work)
    binary = work / "bin"
    binary.mkdir()
    provider = binary / "codex"
    provider.write_text('''#!/usr/local/bin/python
import json,sys,time
from pathlib import Path
request=json.load(sys.stdin)
assert Path.cwd() == Path(Path.cwd().anchor)
schema=json.loads(Path(sys.argv[sys.argv.index("--output-schema")+1]).read_text())
assert list(schema["properties"]["action"]["anyOf"][2]["properties"]) == ["tool","arguments"]
assert set(request["tools"]["read_source"]["arguments"]["properties"]) == {"path","start","lines"}
context=request["context"]
assert "runtime" in context["capabilities"]
assert isinstance(context["prior_history"],list)
history=context["recent_history"]
if context["objective"] == "exercise":
    history=[*context["prior_history"], *history]
if context["objective"] == "controller drift":
    if history:
        folder=Path(sys.argv[sys.argv.index("--output-schema")+1]).parent
        (folder/"ProviderReady.json").write_text("{}")
        until=time.monotonic()+30
        while not (folder/"Release.json").exists():
            if time.monotonic()>until:raise RuntimeError("controller drift peer was not released")
            time.sleep(.02)
    action={"tool":"read_source","arguments":{"path":"src/convert/adapters/solidworks/InvestigatorFixture.py","start":1,"lines":1 if history else 20}}
elif context["objective"] == "repeat":
    action={"tool":"overview","arguments":{}}
elif context["objective"] == "provider failure":
    raise SystemExit(3)
elif not history:
    action={"tool":"read_source","arguments":{"path":"src/convert/adapters/solidworks/InvestigatorFixture.py","start":1,"lines":20}}
elif len(history)==1:
    assert "if Value:\\n" in history[-1]["result"]["text"]
    action={"tool":"stage_edit","arguments":{"path":"src/convert/adapters/solidworks/InvestigatorFixture.py","sha256":history[-1]["result"]["sha256"],"edits":[{"start":1,"end":2,"text":"Value = 2\\n"}]}}
elif len(history)==2:
    action={"tool":"create_note","arguments":{"path":"Documentation/Changes/Escape/Leak.md","text":"must remain isolated"}}
else:
    action={"tool":"stop","arguments":{"summary":"process fixture complete"}}
Path(sys.argv[sys.argv.index("--output-last-message")+1]).write_text(json.dumps({"reason":"exercise the real host tool boundary","action":action}))
''')
    provider.chmod(0o755)
    env = {**os.environ, "PATH": str(binary) + os.pathsep + os.environ["PATH"],
           "PYTHONPATH": str(fixture / "src") + os.pathsep + str(fixture / "Cli"), "PYTHONDONTWRITEBYTECODE": "1"}
    shared = work / "Shared"
    for index in range(100):
        prior = shared / "Legacy" / str(index)
        prior.mkdir(parents=True)
        (prior / "Request.json").write_text(json.dumps({"charge": index + 1}))
    legacy = {str(path): path.read_bytes() for path in shared.rglob("Request.json")}
    profile = {"schema": 1, "directory": str(work / "Run"), "shared_ledger": str(shared),
               "controller_revision": revision, "native_root": str(native_root), "native_revision": revision,
               "host": None, "catalogues": [], "authorization": {"mode": "unlimited", "total_calls": None,
               "basis": "explicit process fixture authorization", "approved_at": "2026-12-09T00:00:00+00:00"},
               "image": "sha256:" + "a" * 64, "model": "gpt-6.2-sol", "effort": "medium",
               "objective": "exercise", "no_progress_limit": 2}
    config = work / "Config.json"
    config.write_text(json.dumps(profile))
    cli = [sys.executable, "-m", "KitCli", "research", "--root", str(fixture), "investigator", "--config", str(config)]
    command([*cli, "run", "--steps", "1"], fixture, env)
    status = json.loads(command([*cli, "status"], fixture, env))
    if status["status"] != "step_boundary" or status["completed_decisions"] != 1:
        raise RuntimeError("initial CLI decision did not execute its host tool")
    prior_manifest = (Path(profile["directory"]) / "Manifest.json").read_bytes()
    prior_status = (Path(profile["directory"]) / "Status.json").read_bytes()
    prior_charges = len(list(shared.rglob("Request.json")))
    descriptor = {"root": str(native_root), "revision": revision, "binding": str(work / "MissingBinding.json"),
                  "binding_sha256": "0" * 64}
    profile["loader"] = descriptor
    config.write_text(json.dumps(profile))
    admission = hashlib.sha256((json.dumps(descriptor, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()).hexdigest()
    command([*cli, "run", "--upgrade-from", revision, "--admit-loader", admission], fixture, env, expected=1)
    if ((Path(profile["directory"]) / "Manifest.json").read_bytes() != prior_manifest
            or (Path(profile["directory"]) / "Status.json").read_bytes() != prior_status
            or len(list(shared.rglob("Request.json"))) != prior_charges):
        raise RuntimeError("invalid loader admission changed campaign state or charges")
    binding_store = work / "LoaderBinding"
    binding_store.mkdir()
    (binding_store / "Receipt.key").write_bytes(b"k" * 32)
    bound = {"schema": 1, "store": str(binding_store), "target_version": "1.0.0.0", "dependencies_sha256": "a" * 64}
    for name in ("target", "node"):
        path = binding_store / (name + ".fixture")
        path.write_bytes(b"independently authored integration protocol fixture")
        bound[name], bound[name + "_sha256"] = str(path), hashlib.sha256(path.read_bytes()).hexdigest()
    for name in ("rea", "ghidra", "java"):
        path = binding_store / name
        path.mkdir()
        bound[name], bound[name + "_sha256"] = str(path), "a" * 64
    binding = binding_store / "Binding.json"
    binding.write_text(json.dumps(bound))
    descriptor.update(binding=str(binding), binding_sha256=hashlib.sha256(binding.read_bytes()).hexdigest())
    config.write_text(json.dumps(profile))
    command([*cli, "run", "--steps", "1", "--upgrade-from", revision], fixture, env, expected=1)
    if (Path(profile["directory"]) / "Status.json").read_bytes() != prior_status:
        raise RuntimeError("missing loader admission replaced prior campaign status")
    command([*cli, "run", "--steps", "1", "--upgrade-from", revision, "--admit-loader", "0" * 64], fixture, env, expected=1)
    if (Path(profile["directory"]) / "Status.json").read_bytes() != prior_status:
        raise RuntimeError("incorrect loader admission replaced prior campaign status")
    if (Path(profile["directory"]) / "Manifest.json").read_bytes() != prior_manifest or len(list(shared.rglob("Request.json"))) != prior_charges:
        raise RuntimeError("unapproved loader changed campaign state or charges")
    admission = hashlib.sha256((json.dumps(descriptor, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()).hexdigest()
    prior_scope = json.loads(prior_manifest)["configuration_sha256"]
    historical_response = shared / "Investigator" / prior_scope / "Decision000001/Response.json"
    retained_response = historical_response.read_bytes()
    try:
        altered = json.loads(retained_response)
        altered["action"]["arguments"]["path"] = "C:/Users/Example/private"
        historical_response.write_text(json.dumps(altered))
        command([*cli, "run", "--steps", "1", "--upgrade-from", revision, "--admit-loader", admission], fixture, env, expected=1)
        if ((Path(profile["directory"]) / "Status.json").read_bytes() != prior_status
                or (Path(profile["directory"]) / "Manifest.json").read_bytes() != prior_manifest
                or len(list(shared.rglob("Request.json"))) != prior_charges):
            raise RuntimeError("private historical action changed campaign or charged a model")
    finally:
        historical_response.write_bytes(retained_response)
    command([*cli, "run", "--steps", "1", "--upgrade-from", revision, "--admit-loader", admission], fixture, env)
    admitted_manifest = json.loads((Path(profile["directory"]) / "Manifest.json").read_bytes())
    if not admitted_manifest.get("prior_scopes"):
        raise RuntimeError("controller admission lost its prior decision scope")
    admitted_inputs = [json.loads(path.read_bytes()) for path in shared.rglob("Input.json")]
    if not any(item["context"].get("prior_history") for item in admitted_inputs):
        raise RuntimeError("controller upgrade discarded completed research history")
    sources_relative = json.loads((Path(profile["directory"]) / "Manifest.json").read_bytes())["sources_relative"]
    active_workspace = Path(profile["directory"]) / sources_relative / "Worktree"
    escape = active_workspace / "Documentation/Changes/Escape"
    escape.parent.mkdir(parents=True, exist_ok=True)
    outside = work / "Outside"
    outside.mkdir()
    escape.symlink_to(outside, target_is_directory=True)
    command([*cli, "pause"], fixture, env)
    command([*cli, "run"], fixture, env)
    if json.loads(command([*cli, "status"], fixture, env))["status"] != "paused":
        raise RuntimeError("pause did not stop the next model charge")
    command([*cli, "resume"], fixture, env)
    command([*cli, "run"], fixture, env)
    status = json.loads(command([*cli, "status"], fixture, env))
    proposed = active_workspace / source.relative_to(fixture)
    if status["status"] != "stopped" or status["completed_decisions"] != 3 or not proposed.read_text().startswith("Value = 2\n"):
        raise RuntimeError("restart did not replay receipts and execute a pinned isolated source edit")
    if list(outside.iterdir()):
        raise RuntimeError("source proposal followed an ancestor symlink outside its worktree")
    if not source.read_text().startswith("Value = 1\n"):
        raise RuntimeError("proposal modified trusted source")
    inputs = list(shared.rglob("Input.json"))
    for path in inputs:
        text = path.read_text()
        if secret in text or "C:/Users/Example" in text or str(work) in text:
            raise RuntimeError("private source reached a provider input")
    for name, content in legacy.items():
        if Path(name).read_bytes() != content:
            raise RuntimeError("historical charge was modified")
    if len(list(shared.rglob("Request.json"))) != 104:
        raise RuntimeError("restart double charged a saved response")
    marker = fixture / "ControllerRevision.md"
    marker.write_text("Controller upgrade fixture\n")
    command(["git", "add", "ControllerRevision.md"], fixture)
    command(["git", "-c", "user.name=Process", "-c", "user.email=process@example.invalid", "commit", "-qm", "controller upgrade"], fixture)
    newer = command(["git", "rev-parse", "HEAD"], fixture).strip()
    profile["controller_revision"] = newer
    config.write_text(json.dumps(profile))
    command([*cli, "run", "--steps", "1"], fixture, env, expected=1)
    command([*cli, "run", "--steps", "1", "--upgrade-from", revision], fixture, env)
    upgraded = json.loads(command([*cli, "status"], fixture, env))
    generation = Path(profile["directory"]) / json.loads((Path(profile["directory"]) / "Manifest.json").read_bytes())["sources_relative"] / "Worktree"
    if (upgraded.get("upgraded_from") != revision or not proposed.read_text().startswith("Value = 2\n")
            or not (generation / source.relative_to(fixture)).read_text().startswith("Value = 1\n")
            or len(list(shared.rglob("Request.json"))) != 105):
        raise RuntimeError("checked controller upgrade lost prior proposals or reservations")
    profile.update(directory=str(work / "Repeat"), objective="repeat")
    config.write_text(json.dumps(profile))
    command([*cli, "run"], fixture, env)
    repeat = json.loads(command([*cli, "status"], fixture, env))
    if repeat["status"] != "no_progress" or repeat["completed_decisions"] != 2:
        raise RuntimeError("unchanged tool actions did not stop spending")
    profile.update(directory=str(work / "Interrupted"), objective="provider failure")
    config.write_text(json.dumps(profile))
    command([*cli, "run"], fixture, env)
    before = len(list(shared.rglob("Request.json")))
    command([*cli, "run"], fixture, env)
    interrupted = json.loads(command([*cli, "status"], fixture, env))
    if interrupted["status"] != "interrupted_model_request" or len(list(shared.rglob("Request.json"))) != before:
        raise RuntimeError("interrupted provider was retried without a new authorization")
    profile.update(directory=str(work / "Capped"), objective="exercise", authorization={
        "mode": "limited", "total_calls": 100, "basis": "exhausted historical fixture", "approved_at": "2026-12-09T00:00:00+00:00"})
    config.write_text(json.dumps(profile))
    command([*cli, "run"], fixture, env, expected=1)
    if len(list(shared.rglob("Request.json"))) != before:
        raise RuntimeError("cumulative model cap was evaded")
    command([sys.executable, str(fixture / "re/automation/Investigator/NativeExitCheck.py"), str(work / "NativeExit")], fixture, env)
    profile.update(directory=str(work / "Drift"), objective="controller drift", authorization={
        "mode": "unlimited", "total_calls": None, "basis": "explicit process fixture authorization", "approved_at": "2026-12-09T00:00:00+00:00"})
    config.write_text(json.dumps(profile))
    drift = subprocess.Popen([*cli, "run"], cwd=fixture, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    changed = fixture / "re/automation/InferenceSearch.py"
    original = changed.read_bytes()
    try:
        until = time.monotonic() + 60
        ready = []
        while not ready:
            ready = list(shared.rglob("ProviderReady.json"))
            if drift.poll() is not None or time.monotonic() > until:
                raise RuntimeError("controller drift peer did not reach its second decision")
            time.sleep(.02)
        charged = len(list(shared.rglob("Request.json")))
        changed.write_bytes(original + b"\nControllerDriftBinding = True\n")
        (ready[0].parent / "Release.json").write_text("{}")
        output, error = drift.communicate(timeout=30)
        if drift.returncode != 1 or len(list(shared.rglob("Request.json"))) != charged:
            raise RuntimeError("controller drift did not reject further execution or preserved charges")
        drift_state = json.loads(command([*cli, "status"], fixture, env))
        if drift_state["status"] != "failed" or drift_state["completed_decisions"] != 1 or (ready[0].parent / "ToolIntent.json").exists():
            raise RuntimeError("a tool executed after trusted controller source changed")
        command([*cli, "run"], fixture, env, expected=1)
        if len(list(shared.rglob("Request.json"))) != charged:
            raise RuntimeError("dirty controller restart reserved another model request")
    finally:
        changed.write_bytes(original)
        if drift.poll() is None:
            drift.kill()
            drift.wait()
    missing = fixture / "src/numpy.py"
    missing.write_text("raise ImportError('protocol fixture numerical runtime absence')\n")
    command(["git", "add", "src/numpy.py"], fixture)
    command(["git", "-c", "user.name=Process", "-c", "user.email=process@example.invalid", "commit", "-qm", "runtime fixture"], fixture)
    profile.update(directory=str(work / "RuntimeBlocked"), objective="exercise", catalogues=[{"report": "not_read"}],
                   controller_revision=command(["git", "rev-parse", "HEAD"], fixture).strip())
    config.write_text(json.dumps(profile))
    before = len(list(shared.rglob("Request.json")))
    command([*cli, "run"], fixture, env, expected=1)
    if len(list(shared.rglob("Request.json"))) != before or (Path(profile["directory"]) / "Manifest.json").exists():
        raise RuntimeError("missing numerical runtime changed campaign or charged a model")
    print(json.dumps({"status": "passed", "process_cases": 17, "legacy_charges": 100,
                      "actual_tool_receipts": len(list(shared.rglob("ToolResult.json"))),
                      "privacy": "provider input checked", "native_acceptance": "not_established"}))


if __name__ == "__main__":
    with TemporaryDirectory() as temporary:
        exercise(Path(__file__).resolve().parents[3], Path(temporary))
