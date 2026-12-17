"""Exercise the installed refill builder up to its subprocess boundary without dispatch."""
import ast
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

import ResearchDefault as installer


class Prepared(Exception):
    pass


def trial(home):
    guard = home / "RuntimeGuard"
    guard.mkdir()
    for name in ("GuardCombined.py", "ParallelHost.py", "MemoryAdmission.py", "CombinedDeployment.json", "ParallelHostFallback.json"):
        shutil.copyfile(installer.LIVE / name, guard / name)
    baseline = {p.name: p.read_bytes() for p in guard.iterdir()}
    sentinel = home / "Run05"
    sentinel.mkdir()
    (sentinel / "SolidWorksHost.json").write_bytes(b"sealed control")
    worker = "from pathlib import Path; import sys,json,ResearchDefault as r; print(json.dumps(r.apply(Path(sys.argv[1]))))"
    argv = [sys.executable, "-B", "-c", worker, str(guard)]
    first = subprocess.check_output(argv, cwd=pathlib.Path(__file__).parent)
    installed = json.loads(subprocess.check_output(argv, cwd=pathlib.Path(__file__).parent))
    assert json.loads(first) == installed
    assert installed["installed"]
    for name, raw in baseline.items():
        if name != "GuardCombined.py":
            assert (guard / name).read_bytes() == raw
    config = json.loads(baseline["CombinedDeployment.json"])
    root = pathlib.Path(config["source_root"])
    sys.path[:0] = [str(guard), str(root / "re/automation"), str(root / "src")]
    # Verify the installed ladder, not the candidate ladder used to derive the host.
    sys.modules.pop("ParallelHost", None)
    from ParallelHost import ParallelHost
    sys.modules.pop("ParallelHost")
    sys.path.insert(0, str(installer.MODULES))
    from InferenceGrid.FeatureCatalogue import ReadCatalogue
    from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
    from InferenceGrid.Authoring.ReadCases import MakeCase
    policy = ParallelHost(config["generated_host_policy"], guard)
    tree = ast.parse((guard / "GuardCombined.py").read_text())
    tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in ("prepare_next", "successor_inputs", "settled_deployment")]
    plans = {}
    def prepare(argv, **kwargs):
        assert "--native-ready" not in argv and "--resume" not in argv
        mode = argv[argv.index("--capture-mode") + 1]
        run = pathlib.Path(argv[argv.index("--directory") + 1])
        assert run.parent == home and not run.exists()
        host = json.loads(pathlib.Path(argv[argv.index("--solidworks-host") + 1]).read_bytes())
        result = subprocess.run([*argv, "--prepare-only"], **kwargs)
        if result.returncode:
            raise RuntimeError(pathlib.Path(kwargs["stderr"].name).read_text(errors="replace") + pathlib.Path(kwargs["stdout"].name).read_text(errors="replace")[-2000:])
        plan = json.loads((run / "AuthoringPlan.json").read_bytes())
        expected = "document_reopen" if mode == "discovery" else "fresh_process"
        assert plan.get("solidworks_verification_mode", "fresh_process") == host["verification_mode"] == expected
        if mode == "discovery":
            assert host["routine_owner"] == "batch" and plan["solidworks_batch_size"] == 1
        assert not (run / "NativeAttempts").exists() and not (run / "Store").exists()
        plans[mode] = dict(mode=expected, plan_sha256=installer.digest((run / "AuthoringPlan.json").read_bytes()))
        raise Prepared
    proxy = SimpleNamespace(run=prepare, check_output=subprocess.check_output, DEVNULL=subprocess.DEVNULL)
    env = dict(root=root, pin=config["source_pin"], guard=guard, home=home, host_policy=policy,
               deployment=config, catalogue=ReadCatalogue(root / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json", None),
               processes=lambda: [], HasCapturePause=lambda entries: False, GenerationMemory=lambda *args: True,
               wmi=SimpleNamespace(ExecQuery=lambda _: [SimpleNamespace(FreePhysicalMemory=64*1024**2)]),
               BuildAuthorPlan=BuildAuthorPlan, MakeCase=MakeCase, json=json, sys=sys, time=time,
               pathlib=pathlib, hashlib=hashlib, subprocess=proxy)
    exec(compile(tree, "installed refill", "exec"), env)
    saved = json.loads((installer.LIVE / "Status.json").read_bytes())
    recovered = env["settled_deployment"](config, saved)
    assert [row["hashes"] for row in recovered["cohorts"]] == [row["hashes"] for row in saved["cohorts"]]
    assert recovered["restore_state"]["next_case_counter"] == saved["next_case_counter"]
    for previous in (6, 7, 8):
        env.update(entries=[dict(name=f"Run{previous:02}", run=str(sentinel))], known=set(), state=dict(next_case_counter=1))
        try:
            env["prepare_next"](1)
        except Prepared:
            continue
        raise AssertionError("prepare boundary was not reached")
    assert (sentinel / "SolidWorksHost.json").read_bytes() == b"sealed control"
    host = pathlib.Path(installed["host"])
    patched = (guard / "GuardCombined.py").read_bytes()
    backup = home / "OriginalGuard.py"
    original = baseline["GuardCombined.py"]
    backup.write_bytes(original)
    host.write_bytes(b"drift")
    try:
        installer.apply(guard)
    except ValueError as exc:
        assert "bytes changed" in str(exc)
    else:
        raise AssertionError("host drift accepted")
    restore_worker = "import sys,json; from pathlib import Path; import ResearchDefault as r; print(json.dumps(r.restore(Path(sys.argv[1]),Path(sys.argv[2]))))"
    restore_cmd = [sys.executable, "-B", "-c", restore_worker, str(guard), str(backup)]
    guard_path = guard / "GuardCombined.py"
    outcomes = {}
    for case in ("corrupt_host", "missing_host", "guard_drift", "backup_drift"):
        guard_path.write_bytes(b"unrelated guard" if case == "guard_drift" else patched)
        backup.write_bytes(b"untrusted backup" if case == "backup_drift" else original)
        if case == "missing_host":
            host.unlink()
        before = guard_path.read_bytes()
        result = subprocess.run(restore_cmd, cwd=pathlib.Path(__file__).parent, capture_output=True, timeout=30)
        if case in ("guard_drift", "backup_drift"):
            path = guard_path if case == "guard_drift" else backup
            assert result.returncode and f"bytes changed: {path}" in result.stderr.decode()
            assert guard_path.read_bytes() == before
            outcomes[case] = "refused before replacement"
        else:
            assert result.returncode == 0, result.stderr
            assert json.loads(result.stdout)["guard_sha256"] == installer.ORIGINAL
            assert guard_path.read_bytes() == original
            assert (host.read_bytes() == b"drift") if case == "corrupt_host" else not host.exists()
            repeated = subprocess.check_output(restore_cmd, cwd=pathlib.Path(__file__).parent, timeout=30)
            assert result.stdout == repeated
            outcomes[case] = "restored and idempotent"
    return dict(restore=outcomes, plans=plans, checkpoint_cohorts=len(saved["cohorts"]), next_case_counter=saved["next_case_counter"], retry="idempotent", host_drift="rejected", sealed_control="unchanged",
                live=installer.report(installer.LIVE), native_dispatch=False)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        print(json.dumps(trial(pathlib.Path(work)), indent=2))
