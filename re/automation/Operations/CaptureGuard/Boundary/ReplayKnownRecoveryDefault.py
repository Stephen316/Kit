"""Replay the scoped installer and prepare-only cohort selection on a private copy."""

import argparse
import ast
import datetime
import hashlib
import json
import os
import pathlib
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

import KnownRecoveryDefault as installer
import ResearchDefault as research


class Prepared(Exception):
    pass


def copy_inputs(home):
    runtime = home / "RuntimeGuard"
    runtime.mkdir()
    names = ("GuardCombined.py", "ParallelHost.py", "MemoryAdmission.py",
             "CombinedDeployment.json", installer.FALLBACK, research.ROUTINE_HOST + ".json")
    for name in names:
        (runtime / name).write_bytes(installer.share_read(installer.LIVE / name))
    # The live guard may already carry a recovery layer; every replay starts from the discovery default.
    base = research.render(installer.LIVE, installer.LIVE / (research.ROUTINE_HOST + ".json"),
                           installer.checked(research.BACKUP, research.ORIGINAL))
    assert research.digest(base) == installer.BASE_GUARD
    (runtime / "GuardCombined.py").write_bytes(base)
    config = json.loads((runtime / "CombinedDeployment.json").read_bytes())
    for row in config["generated_host_policy"].values():
        path = Path(row["path"])
        (home / path.name).write_bytes(installer.checked(path, row["sha256"]))
    stage = installer.stage_for(runtime)
    stage_raws = installer.stage_inputs(research.STAGE)
    evidence = installer.evidence_pins(json.loads(stage_raws["Manifest.json"]))
    for relative, raw in stage_raws.items():
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    for name, pin in evidence.items():
        target = stage / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(installer.checked(research.STAGE / name, pin))
    return runtime, config, names, len(evidence)


def run_operation(runtime, action, free_bytes):
    command = ("import sys,json; from pathlib import Path; sys.path.insert(0,sys.argv[1]); "
               "from KnownRecoveryDefault import operate; "
               "print(json.dumps(operate(Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]))))")
    return subprocess.run([sys.executable, "-I", "-B", "-c", command, str(Path(__file__).parent),
                           str(runtime), action, str(free_bytes)], capture_output=True, check=False,
                          text=True, timeout=90)


def success(runtime, action, free_bytes):
    result = run_operation(runtime, action, free_bytes)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def restore_refusals(runtime, free_bytes):
    active = runtime / installer.BUNDLE / "State" / installer.FALLBACK
    history = active.parent / "ParallelHostFallbackJournal" / (installer.FALLBACK_PIN + ".json")
    checked_files = {
        runtime / "GuardCombined.py": "unexpected guard bytes",
        runtime / installer.FALLBACK: "bytes changed:",
    }
    refusals = {}
    guard = runtime / "GuardCombined.py"
    for path, error in checked_files.items():
        original = path.read_bytes()
        path.write_bytes(b"unexpected bytes")
        before = guard.read_bytes()
        result = run_operation(runtime, "restore", free_bytes)
        assert result.returncode and error in result.stderr, result.stderr
        assert guard.read_bytes() == before and path.read_bytes() == b"unexpected bytes"
        path.write_bytes(original)
        refusals[path.relative_to(runtime).as_posix()] = "refused before replacement"
    active_guard = guard.read_bytes()
    for path in (runtime / installer.BUNDLE / "Modules/KnownWer.py", active, history):
        original = path.read_bytes()
        path.write_bytes(b"unexpected bytes")
        restored = success(runtime, "restore", free_bytes)
        assert restored["guard_sha256"] == installer.BASE_GUARD and path.read_bytes() == b"unexpected bytes"
        path.write_bytes(original)
        guard.write_bytes(active_guard)
        assert success(runtime, "verify", free_bytes)["installed"]
        refusals[path.relative_to(runtime).as_posix()] = "restored despite damaged recovery payload"
    return refusals


def upgrade_trial(runtime, free_bytes):
    guard = runtime / "GuardCombined.py"
    matcher = runtime / installer.BUNDLE / "Modules/KnownWer.py"
    current = success(runtime, "verify", free_bytes)
    original = (runtime / installer.BUNDLE / "GuardBefore.py").read_bytes()
    previous_guard = installer.render(original, installer.PREVIOUS_MODULES)
    previous_matcher = installer.checked(installer.stage_for(runtime) / "Files/KnownWer.py",
                                         installer.PREVIOUS_MODULES["KnownWer.py"])
    assert research.digest(previous_guard) == installer.PREVIOUS_GUARD

    def first_install():
        guard.write_bytes(previous_guard)
        matcher.write_bytes(previous_matcher)

    first_install()
    stale = run_operation(runtime, "verify", free_bytes)
    assert stale.returncode and "unexpected guard bytes" in stale.stderr
    assert success(runtime, "upgrade", free_bytes) == success(runtime, "upgrade", free_bytes) == current
    guard.write_bytes(previous_guard)
    assert success(runtime, "upgrade", free_bytes) == current
    first_install()
    matcher.write_bytes(b"unexpected bytes")
    refused = run_operation(runtime, "upgrade", free_bytes)
    assert refused.returncode and "bytes changed" in refused.stderr
    assert guard.read_bytes() == previous_guard and matcher.read_bytes() == b"unexpected bytes"
    first_install()
    restored = success(runtime, "restore", free_bytes)
    assert restored["guard_sha256"] == installer.BASE_GUARD
    guard.write_bytes(previous_guard)
    assert success(runtime, "upgrade", free_bytes) == current
    return dict(upgrade="verified twice from the first install", interrupted_upgrade="resumed after the matcher was published",
                damaged_matcher="refused without publication", restore_from_first_install=restored["guard_sha256"])


def live_wer(runtime):
    program = """
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from KnownWer import MatchWer
result={}
for name,path in json.loads(sys.argv[3]).items():
    match=MatchWer(json.loads(Path(path).read_bytes()),sys.argv[2])
    result[name]=None if match is None else match['report_id']
print(json.dumps(result))
"""
    lifetimes = dict(
        Run18=r"D:\Cg27A\Run18\NativeAttempts\18f060fab4c9b8b4-626ca0dc\Capture\first-jb529ac_\Lifetime.json",
        Run20=r"D:\Cg27A\Run20\NativeAttempts\18f11c4af5b62734-9552dadc\Capture\first-ls_qhnk_\Lifetime.json",
        Run21=r"D:\Cg27A\Run21\NativeAttempts\18f12014eae3f728-0e688beb\Capture\first-ajiprtc7\Lifetime.json")
    archive = runtime.parent / "LiveWer"
    archive.mkdir()
    result = subprocess.run([sys.executable, "-I", "-B", "-c", program, str(runtime / installer.BUNDLE / "Modules"),
                             str(archive), json.dumps(lifetimes)], capture_output=True, check=True, text=True, timeout=120)
    matches = json.loads(result.stdout)
    assert matches["Run18"] and matches["Run20"] and matches["Run21"] is None, matches
    return matches


def measure_free_memory():
    import win32com.client

    wmi = win32com.client.GetObject("winmgmts:root/cimv2")
    return int(next(iter(wmi.ExecQuery("SELECT FreePhysicalMemory FROM Win32_OperatingSystem"))).FreePhysicalMemory) * 1024


def prepared_modes(runtime, config, free_bytes):
    home = runtime.parent
    state_dir = runtime / installer.BUNDLE / "State"
    sys.path[:0] = [str(runtime / installer.BUNDLE / "Modules")]
    from MemoryAdmission import GenerationMemory, HasCapturePause
    import ParallelHost as policy_module

    read_host = policy_module.ReadHost

    def read_copy(record):
        return read_host(dict(record, path=str(home / Path(record["path"]).name)))

    policy_module.ReadHost = read_copy
    policy = policy_module.ParallelHost(config["generated_host_policy"], state_dir)
    selected, selected_record = policy.select(free_memory_bytes=free_bytes, budget=config["memory_admission"])
    assert selected is not None
    measured = policy.last_admission

    root = Path(config["source_root"])
    sys.path[:0] = [str(root / "re/automation"), str(root / "src")]
    from InferenceGrid.FeatureCatalogue import ReadCatalogue
    from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
    from InferenceGrid.Authoring.ReadCases import MakeCase

    tree = ast.parse((runtime / "GuardCombined.py").read_bytes())
    functions = ("prepare_next", "successor_inputs", "observe_recovery")
    tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in functions]
    live_host = installer.LIVE / (research.ROUTINE_HOST + ".json")
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and node.value == str(live_host):
            node.value = str(runtime / live_host.name)
    plans = {}

    def prepare(argv, **kwargs):
        assert "--native-ready" not in argv and "--resume" not in argv
        mode = argv[argv.index("--capture-mode") + 1]
        run = Path(argv[argv.index("--directory") + 1])
        assert run.parent == home and not run.exists()
        host_path = Path(argv[argv.index("--solidworks-host") + 1])
        assert host_path.is_relative_to(home)
        host = json.loads(host_path.read_bytes())
        result = subprocess.run([*argv, "--prepare-only"], **kwargs, timeout=90)
        if result.returncode:
            raise RuntimeError(Path(kwargs["stderr"].name).read_text(errors="replace")
                               + Path(kwargs["stdout"].name).read_text(errors="replace")[-2000:])
        raw = (run / "AuthoringPlan.json").read_bytes()
        plan = json.loads(raw)
        expected = "document_reopen" if mode == "discovery" else "fresh_process"
        assert plan.get("solidworks_verification_mode", "fresh_process") == host["verification_mode"] == expected
        if mode == "discovery":
            assert host["routine_owner"] == "batch" and plan["solidworks_batch_size"] == 1
        else:
            assert host["desktop_workers"] == measured["workers"]
        assert not (run / "NativeAttempts").exists() and not (run / "Store").exists()
        plans[mode] = dict(mode=expected, owner=host.get("routine_owner"), workers=host.get("desktop_workers"),
                           host_sha256=research.digest(host_path.read_bytes()), plan_sha256=research.digest(raw))
        raise Prepared

    proxy = SimpleNamespace(run=prepare, check_output=subprocess.check_output, DEVNULL=subprocess.DEVNULL)
    env = dict(root=root, pin=config["source_pin"], guard=runtime, home=home, host_policy=policy,
               deployment=config, catalogue=ReadCatalogue(root / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json", None),
               processes=lambda: [], HasCapturePause=HasCapturePause, GenerationMemory=GenerationMemory,
               wmi=SimpleNamespace(ExecQuery=lambda _: [SimpleNamespace(FreePhysicalMemory=free_bytes // 1024)]),
               BuildAuthorPlan=BuildAuthorPlan, MakeCase=MakeCase, json=json, sys=sys, time=time,
               pathlib=pathlib, hashlib=hashlib, subprocess=proxy)
    exec(compile(tree, "copied refill", "exec"), env)
    routine_control = home / "RoutineControl/NativeAttempts/control/Capture"
    routine_control.mkdir(parents=True)
    (routine_control / "DesktopSchedule.json").write_bytes(b"would fail if counted as a fresh rung")
    for previous in (6, 7, 8):
        env.update(entries=[dict(name=f"Run{previous:02}", run=str(home / "RoutineControl"),
                                 generated_host=selected_record,
                                 capture_host=dict(path=str(runtime / live_host.name), sha256=research.ROUTINE_HOST))],
                   known=set(), state=dict(next_case_counter=1))
        try:
            env["prepare_next"](1)
        except Prepared:
            continue
        raise AssertionError("prepare boundary was not reached")
    return plans, measured



def compose_report(runtime):
    program = """
import json
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[1])
import KnownRecoveryDefault as installer
import ResearchDefault as research
runtime = Path(sys.argv[2])
sys.path.insert(0,str(research.MODULES))
import ParallelHost
read_host = ParallelHost.ReadHost

def read_copy(record):
    return read_host(dict(record,path=str(runtime.parent/Path(record['path']).name)))

def checked(path,pin):
    if path == research.BACKUP:
        path = installer.stage_for(runtime)/'Old/GuardCombined.py'
    elif path.parent == research.LIVE.parent:
        path = runtime.parent/path.name
    return installer.checked(path,pin)

ParallelHost.ReadHost = read_copy
research.checked = checked
print(json.dumps(research.report(runtime)))
"""
    result = subprocess.run([sys.executable, "-I", "-B", "-c", program, str(Path(__file__).parent),
                             str(runtime)], capture_output=True, check=True, text=True, timeout=60)
    return json.loads(result.stdout)


def trial(home):
    runtime, config, names, evidence_count = copy_inputs(home)
    originals = {name: (runtime / name).read_bytes() for name in names}
    free_bytes = measure_free_memory()
    waiting = success(runtime, "verify", free_bytes)
    assert not waiting["installed"] and waiting["recovery_state"] is None
    denied = run_operation(runtime, "activate", 0)
    assert denied.returncode and "measured memory does not admit" in denied.stderr
    assert not (runtime / installer.BUNDLE).exists() and (runtime / "GuardCombined.py").read_bytes() == originals["GuardCombined.py"]
    first = success(runtime, "activate", free_bytes)
    assert first["installed"] and first["recovery_state"]["kind"] == "historical_host_reclassification"
    assert first == success(runtime, "activate", free_bytes) == success(runtime, "verify", free_bytes)
    composition = compose_report(runtime)
    assert composition["installed"] and composition["guard_sha256"] == first["guard_sha256"]
    assert composition["routine_host_sha256"] == research.ROUTINE_HOST
    (runtime / "GuardCombined.py").write_bytes(originals["GuardCombined.py"])
    assert first == success(runtime, "activate", free_bytes)
    state = runtime / installer.BUNDLE / "State"
    archived = state / "ParallelHostFallbackJournal" / (installer.FALLBACK_PIN + ".json")
    assert archived.read_bytes() == originals[installer.FALLBACK]
    transition = json.loads((state / installer.FALLBACK).read_bytes())
    assert transition["history"] == [json.loads(originals[installer.FALLBACK])]
    assert transition["history"][0]["history"][0]["cohort"] == "Run11"
    assert transition["incident_needs_repair"] is False
    proof = transition["reclassified_drops"][0]["proof"]
    installer.checked(Path(proof["event"]["path"]), proof["event"]["sha256"])
    installer.checked(Path(proof["retry"]["path"]), proof["retry"]["sha256"])
    upgraded = upgrade_trial(runtime, free_bytes)
    wer = live_wer(runtime)
    plans, memory = prepared_modes(runtime, config, free_bytes)
    refusals = restore_refusals(runtime, free_bytes)
    restored = success(runtime, "restore", free_bytes)
    assert not restored["installed"]
    assert restored == success(runtime, "restore", free_bytes) == success(runtime, "verify-restored", free_bytes)
    assert originals == {name: (runtime / name).read_bytes() for name in names}
    assert archived.read_bytes() == originals[installer.FALLBACK]
    return dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                candidate_guard_sha256=first["guard_sha256"], restored_guard_sha256=restored["guard_sha256"],
                predecessor_fallback_sha256=installer.FALLBACK_PIN, stage_evidence_files=evidence_count,
                activation="verified twice", interrupted_activation="resumed from published payload",
                research_default_verify="installed on the reviewed composed guard",
                zero_memory_activation="refused without publication",
                restore="verified twice with byte-identical predecessors", restore_refusals=refusals,
                historical_classifications={row["cohort"]: row["kind"] for row in transition["reclassified_drops"]},
                history="exact Run13 fallback archive with unchanged Run11 history",
                selected_ceiling=Path(transition["selected"]["path"]).name,
                first_install_upgrade=upgraded, live_wer_matches=wer,
                measured_memory=memory, plans=plans, routine_excluded_from_fresh_probation=True,
                live_activation=False, native_dispatch=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    scratch_root = Path(tempfile.gettempdir()).resolve(strict=True)
    protected = (installer.LIVE.parent, Path("D:/Cg26E"))
    targets = [scratch_root]
    if args.receipt is not None:
        targets.append(args.receipt.resolve())
    if any(path.is_relative_to(root) for path in targets for root in protected):
        parser.error("replay output must be outside the live capture roots")
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    research.source_check()
    with tempfile.TemporaryDirectory(prefix="KitKnownRecoveryReplay-", dir=scratch_root) as work:
        result = json.dumps(trial(Path(work)), indent=2) + "\n"
    if args.receipt is not None:
        with args.receipt.resolve().open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(result)
    print(result, end="")


if __name__ == "__main__":
    main()
