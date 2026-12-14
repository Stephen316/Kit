import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MODULE = "re/automation/InferenceGrid/Authoring/NativeReport.py"


def command(*args, **options):
    return subprocess.check_output(args, timeout=300, **options).decode().strip()


def main():
    mode, directory = sys.argv[1], Path(sys.argv[2])
    directory.mkdir()
    capture = directory / "Capture"
    command(sys.executable, str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),
            str(capture), "fresh_process", "--grouped")
    source = capture / "CatalogueResult.json"
    report = json.loads(source.read_bytes())
    report.update(status="failed", supervisor_failures=[{
        "stage": "Authoring", "reason": "resident reader lifetime failed; inspect SolidworksReaderSession.json"}])
    source.write_text(json.dumps(report), encoding="utf-8")
    original_report = source.read_bytes()
    digest = hashlib.sha256(original_report).hexdigest()
    (capture / "SolidworksReaderSession.json").write_text(json.dumps({
        "status": "ready", "returncode": 0, "memory_failure": None, "cancelled": None,
        "failures": ["session claim validation failed" if mode == "unknown" else
                     "inference metadata exceeds its structural limit"]}), encoding="utf-8")
    checkout = directory / "Checkout"
    command("git", "clone", "--shared", "--no-checkout", "--quiet", str(ROOT), str(checkout))
    command("git", "-C", str(checkout), "sparse-checkout", "set", "src", "Cli", "re/automation")
    command("git", "-C", str(checkout), "checkout", "--quiet", "HEAD")
    native_base = command("git", "-C", str(checkout), "rev-parse", "HEAD")
    fixed = (checkout / MODULE).read_text()
    if mode != "baseline":
        (checkout / MODULE).write_text(
            "from InferenceInputs import parse_metadata\ndef ParseNativeReport(raw):\n    return parse_metadata(raw)\n")
        command("git", "-C", str(checkout), "add", MODULE)
        command("git", "-C", str(checkout), "-c", "user.name=Reader recovery fixture", "-c",
                "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "Pin reader refusal")
    base = command("git", "-C", str(checkout), "rev-parse", "HEAD")
    profile = {"image": "sha256:" + "a" * 64,
               "modules": ["src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"],
               "guidance": "Preserve the independently measured native data", "max_calls": 1}
    (directory / "Profile.json").write_text(json.dumps(profile))
    state = directory / "State"
    encode = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"
    scope = state / hashlib.sha256(encode([native_base, {key: value for key, value in profile.items() if key != "max_calls"}])).hexdigest()
    scope.mkdir(parents=True)
    if mode in {"limit", "interrupted"}:
        owner = scope / ("Existing" if mode == "limit" else "Tooling-" + hashlib.sha256(encode([base, digest])).hexdigest())
        owner.mkdir()
        (owner / "Request.json").write_text("{}")
    bindir = directory / "Bin"
    bindir.mkdir()
    candidate = fixed if mode != "refuted" else "import json\ndef ParseNativeReport(raw):\n    return json.loads(raw)\n"
    (bindir / "Answer.json").write_text(json.dumps({MODULE: candidate}))
    peer = ROOT / "re/automation/Acceptance/ReaderReportRecovery/ProtocolPeer.py"
    for name in ("docker", "codex"):
        launcher = bindir / name
        launcher.write_text(f'#!{sys.executable}\nimport os,runpy\nos.environ["KIT_TOOLING_PROGRAM"]={name!r}\nrunpy.run_path({str(peer)!r}, run_name="__main__")\n')
        launcher.chmod(0o755)
    environment = {**os.environ, "PATH": str(bindir) + os.pathsep + os.environ["PATH"],
                   "PYTHONPATH": str(checkout / "re/automation") + os.pathsep + str(checkout / "src"),
                   "KIT_TOOLING_PEER": str(bindir)}
    argv = [sys.executable, "-m", "EncoderRoundTrip.ToolingRepair", "--root", str(checkout),
            "--catalogue", str(source), "--sha256", digest, "--store", str(capture / "Store"),
            "--profile", str(directory / "Profile.json"), "--state", str(state), "--native-base", native_base]
    expected = "recovered_offline" if mode in {"baseline", "candidate"} else "refuted" if mode == "refuted" else "blocked"
    results = []
    for _ in range(2):
        reply = subprocess.run(argv, env=environment, capture_output=True, text=True, timeout=300)
        assert reply.returncode == (0 if expected == "recovered_offline" else 2), reply.stdout + reply.stderr
        result = json.loads(reply.stdout)
        assert result["status"] == expected, result
        results.append(result)
    assert results[0] == results[1]
    calls = (bindir / "Calls.txt").read_text().splitlines() if (bindir / "Calls.txt").exists() else []
    assert calls.count("codex") == (1 if mode in {"candidate", "refuted"} else 0)
    assert len(list(scope.glob("*/Request.json"))) == (0 if mode in {"baseline", "unknown"} else 1)
    assert source.read_bytes() == original_report
    assert (checkout / MODULE).read_text() == (fixed if mode == "baseline" else
        "from InferenceInputs import parse_metadata\ndef ParseNativeReport(raw):\n    return parse_metadata(raw)\n")
    if expected == "recovered_offline":
        replay = json.loads(Path(result["replay"]).read_bytes())
        assert replay["native_acceptance"] == "not_established" and replay["portable_complete"] is False
        assert replay["archives"] >= 2 and len(replay["cases"]) >= 1
    print(json.dumps({"status": "passed", "scenario": mode, "calls": calls.count("codex")}))


if __name__ == "__main__":
    main()
