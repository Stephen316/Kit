import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Investigator.Storage import digest, record, read, encoded


def command(args, cwd, env=None, expected=0, input=None):
    result = subprocess.run(args, cwd=cwd, env=env, input=input, capture_output=True, timeout=180)
    if result.returncode != expected:
        raise RuntimeError("lifecycle process failed: " + result.stderr.decode(errors="replace")[-1600:])
    return result.stdout.decode().strip()


def snapshot(directory):
    values = {}
    for folder, directories, files in os.walk(directory):
        directories[:] = [name for name in directories if name not in {"Worktree", ".git"}]
        for name in files:
            path = Path(folder) / name
            if path.suffix == ".json":
                values[str(path.relative_to(directory))] = digest(path.read_bytes())
    return values


def exercise(root, work):
    fixture = work / "Source"
    fixture.mkdir(parents=True)
    raw = subprocess.check_output(["git", "-C", str(root), "archive", "HEAD", "--", "Cli"])
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        archive.extractall(fixture, filter="data")
    for path in (root / "re/automation").rglob("*.py"):
        if "Acceptance" not in path.relative_to(root).parts:
            target = fixture / path.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    catalogue = Path("re/solidworks/PlannerCatalog/Sources/FeaturePlan.json")
    (fixture / catalogue).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / catalogue, fixture / catalogue)
    for relative in ("Documentation/Reference/Data/Geometry.md", "Documentation/Gotchas/Fusion/Corpus/Scope.md"):
        document = fixture / relative
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text("required source documentation\n")
    source_path = "src/convert/adapters/solidworks/LifecycleFixture.py"
    source = fixture / source_path
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text("Value = 1\n", encoding="utf-8")
    command(["git", "init", "-q", "-b", "fixture"], fixture)
    command(["git", "add", "."], fixture)
    asset = "re/automation/Acceptance/" + "/".join(["Long" * 35] * 3) + "/control-before.json"
    blob = command(["git", "hash-object", "-w", "--stdin"], fixture, input=b"fixture asset\n")
    command(["git", "update-index", "--add", "--cacheinfo", "100644," + blob + "," + asset], fixture)
    command(["git", "update-index", "--skip-worktree", "--", asset], fixture)

    def commit(label):
        command(["git", "-c", "user.name=Process", "-c", "user.email=process@example.invalid", "commit", "-qm", label], fixture)
        return command(["git", "rev-parse", "HEAD"], fixture)

    revision = commit("fixture")
    command(["git", "sparse-checkout", "set", "--no-cone", "/*", "!/re/automation/Acceptance/"], fixture)
    native = work / "Native"
    command(["git", "clone", "--shared", "--no-checkout", "--quiet", str(fixture), str(native)], work)
    command(["git", "-C", str(native), "sparse-checkout", "set", "--no-cone", "/src/", "/re/solidworks/"], work)
    command(["git", "-C", str(native), "checkout"], work)
    directory, shared = work / "Run", work / "Ledger"
    directory.mkdir()
    record(directory / "Pause.json", {"requested_at": "fixture"})
    profile = {"schema": 1, "directory": str(directory), "shared_ledger": str(shared),
        "controller_revision": revision, "native_root": str(native), "native_revision": revision,
        "host": None, "catalogues": [], "authorization": {"mode": "unlimited", "total_calls": None,
        "basis": "explicit process fixture authorization", "approved_at": "2026-12-09T00:00:00+00:00"},
        "image": "sha256:" + "a" * 64, "model": "gpt-6.2-sol", "effort": "medium",
        "objective": "fixture stale setup instruction", "no_progress_limit": 3}
    config = work / "Profile.json"
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(fixture / "src"), str(fixture / "Cli"), str(root / "src")]),
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
           "PATH": os.pathsep.join([str(Path(shutil.which("git")).parent), str(Path(sys.executable).parent),
                                    str(Path(os.environ.get("SystemRoot", "/usr")) / ("System32" if os.name == "nt" else "bin"))])}
    cli = [sys.executable, "-B", "-m", "KitCli", "research", "--root", str(fixture), "investigator", "--config", str(config)]

    def invoke(*args, expected=0):
        record(config, profile)
        return command([*cli, *args], fixture, env, expected)

    invoke("run")
    manifest = read(directory / "Manifest.json")
    first_scope = manifest["configuration_sha256"]
    source_hash = digest(source.read_bytes())
    for number in range(1, 61):
        folder = shared / "Investigator" / first_scope / f"Decision{number:06}"
        action = {"tool": "read_source", "arguments": {"path": source_path, "start": number, "lines": 1}}
        result = {"path": source_path, "sha256": source_hash, "text": r"\x00 \x01 " * 2048}
        if number == 60:
            result["sha256"] = "0" * 64
        if number <= 3:
            action = {"tool": "correlate", "arguments": {"feature": "fixture-boss", "quantity": "depth_mm",
                "stream_id": "fixture-stream", "start": 0, "length": 64}}
            result = {"status": "refuted", "candidates": [{"status": "refuted", "hypothesis": "fixture-four-candidates"}]}
        record(folder / "Request.json", {"charge": number})
        record(folder / "Response.json", {"reason": "completed fixture evidence", "action": action})
        record(folder / "ToolResult.json", result)
        record(folder / "Input.json", {"context": {"owned_native_captures": []}})
    legacy = snapshot(shared)
    previous = revision
    for number in range(10):
        marker = fixture / "ControllerRevision.md"
        marker.write_text("fixture controller revision " + str(number))
        command(["git", "add", "ControllerRevision.md"], fixture)
        profile["controller_revision"] = commit("controller upgrade")
        invoke("run", "--upgrade-from", previous)
        previous = profile["controller_revision"]
    progress = read(directory / "Progress.json")
    if progress["completed_receipts"] != 60 or "fixture-four-candidates" not in json.dumps(progress) or progress["omitted_entries"] < 1:
        raise RuntimeError("old refuted evidence was lost beyond twelve rows or eight upgrades")
    if first_scope not in read(directory / "Manifest.json")["prior_scopes"]:
        raise RuntimeError("old scope ancestry was lost")
    manifest = read(directory / "Manifest.json")
    objective = "reuse existing source and refuted evidence; retained fields remain partial"
    profile["objective"] = objective
    authority = digest({"previous_configuration_sha256": manifest["configuration_sha256"],
        "controller_revision": profile["controller_revision"], "objective": objective})
    preserved = snapshot(directory), snapshot(shared)
    for args in [("run",), ("run", "--upgrade-from", previous),
                 ("run", "--upgrade-from", previous, "--admit-objective", "0" * 64)]:
        invoke(*args, expected=1)
        if (snapshot(directory), snapshot(shared)) != preserved:
            raise RuntimeError("rejected objective admission saved campaign state")
    for field, value in [("shared_ledger", str(work / "OtherLedger")), ("native_revision", "0" * 40),
                         ("authorization", {**profile["authorization"], "total_calls": 1, "mode": "limited"})]:
        original = profile[field]
        profile[field] = value
        invoke("run", "--upgrade-from", previous, "--admit-objective", authority, expected=1)
        profile[field] = original
        if (snapshot(directory), snapshot(shared)) != preserved:
            raise RuntimeError("objective authority changed protected inputs or saved rejected state")
    oldest = shared / "Investigator" / first_scope / "Decision000001/ToolResult.json"
    saved = oldest.read_bytes()
    record(oldest, {"status": "refuted", "private": "C:/Users/Example/private"})
    private_preserved = snapshot(directory), snapshot(shared)
    invoke("run", "--upgrade-from", previous, "--admit-objective", authority, expected=1)
    if (snapshot(directory), snapshot(shared)) != private_preserved:
        raise RuntimeError("private old history mutated state before rejection")
    oldest.write_bytes(saved)
    invoke("run", "--upgrade-from", previous, "--admit-objective", authority)
    if snapshot(shared) != legacy or read(directory / "Manifest.json")["configuration"]["objective"] != objective:
        raise RuntimeError("accepted objective admission changed historical charges or lost objective")
    workspace = directory / read(directory / "Manifest.json")["sources_relative"] / "Worktree"
    if (workspace / "re/automation/Acceptance").exists() or asset not in command(["git", "ls-tree", "-r", "--name-only", "HEAD"], workspace):
        raise RuntimeError("checkout exclusions changed required source identity or materialized denied assets")
    if not (workspace / "Documentation/Reference/Data/Geometry.md").is_file() or not (workspace / "Documentation/Gotchas/Fusion/Corpus/Scope.md").is_file():
        raise RuntimeError("global sparse exclusions removed required documentation")
    scope = read(directory / "Manifest.json")["configuration_sha256"]
    folder = shared / "Investigator" / scope / "Decision000001"
    record(folder / "Request.json", {"charge": 61})
    record(folder / "Response.json", {"reason": "inspect old refutation without repeating evidence work",
        "action": {"tool": "progress_history", "arguments": {"page": 0}}})
    invoke("resume")
    invoke("run", "--steps", "1")
    result = read(folder / "ToolResult.json")
    if (result["rows"][0]["result"]["status"] != "refuted" or len(list(shared.rglob("Request.json"))) != 61
            or len(encoded(result)) > 65536 or not result["rows"][3]["result"]["bounded_projection"]["truncated"]):
        raise RuntimeError("history page tool lost refuted evidence or called a model")
    tail = folder.parent / "Decision000002"
    record(tail / "Request.json", {"charge": 62})
    record(tail / "Response.json", {"reason": "inspect omitted tail and stale source applicability",
        "action": {"tool": "progress_history", "arguments": {"page": 14}}})
    invoke("run", "--steps", "2")
    tail_result = read(tail / "ToolResult.json")
    if tail_result["rows"][-1]["applicability"] != "source_changed_or_unpinned" or tail_result["rows"][-1]["decision"] != "Decision000060":
        raise RuntimeError("paged tail lost obsolete source applicability")
    repeated = folder.parent / "Decision000003"
    record(repeated / "Request.json", {"charge": 63})
    record(repeated / "Response.json", read(shared / "Investigator" / first_scope / "Decision000001/Response.json"))
    invoke("run", "--steps", "3")
    if read(directory / "Status.json")["status"] != "no_progress" or (repeated / "ToolIntent.json").exists():
        raise RuntimeError("controller upgrades reset applicable no-progress counts")
    invoke("pause")
    missing = workspace / source_path
    retained = missing.with_suffix(".retained")
    missing.rename(retained)
    charges = snapshot(shared)
    invoke("run", expected=1)
    if not retained.is_file() or snapshot(shared) != charges:
        raise RuntimeError("partial checkout was reused or changed charges")
    if "core.longpaths" in command(["git", "config", "--local", "--list"], fixture):
        raise RuntimeError("long path support changed repository configuration")
    profile["directory"] = str(work / "ConflictingBranch")
    conflict = Path(profile["directory"])
    conflict.mkdir()
    record(conflict / "Pause.json", {"requested_at": "fixture"})
    branch = "codex/research-agent-" + digest(str(conflict))[:16]
    command(["git", "branch", branch], fixture)
    invoke("run", expected=1)
    if snapshot(shared) != charges or (conflict / "Checkout.json").exists():
        raise RuntimeError("failed git creation was suppressed or charged a model")
    legacy_checkout = {"platform": os.name, "executed": False}
    if os.name == "nt":
        old = work / "LegacyPartial"
        command(["git", "worktree", "add", "--no-checkout", "-b", "legacy-partial", str(old)], fixture)
        attempt = subprocess.run(["git", "-c", "core.longpaths=false", "-C", str(old), "sparse-checkout", "set", "--no-cone", "/re/automation/"], capture_output=True, timeout=120)
        checkout = subprocess.run(["git", "-c", "core.longpaths=false", "-C", str(old), "checkout"], capture_output=True, timeout=120)
        legacy_checkout = {"platform": os.name, "executed": True, "sparse_exit": attempt.returncode,
            "checkout_exit": checkout.returncode, "long_path_error": b"Filename too long" in attempt.stderr + checkout.stderr,
            "asset_materialized": (old / asset).exists()}
    proof = {"status": "passed", "controller_upgrades": 10, "retained_completed_receipts": 60,
        "objective_rejections": 7, "model_calls": 0, "native_launches": 0, "analyzer_launches": 0,
        "original_charges_preserved": True, "denied_long_asset_excluded": True,
        "partial_checkout_refused": True, "git_failure_refused": True, "legacy_checkout": legacy_checkout,
        "cad_acceptance": "not_established"}
    record(work / "Proof.json", proof)
    print(json.dumps(proof))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    if args.directory:
        exercise(root, args.directory.resolve())
    else:
        with TemporaryDirectory() as temporary:
            exercise(root, Path(temporary))
