"""Install the reviewed startup recovery behind the active guard entry point."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import ResearchDefault as research

LIVE = research.LIVE
BUNDLE = "KnownStartupRecovery"
BASE_GUARD = "f4931d6c75dfeb55fb070f04d8413102e3ddfa124caafa01886875097efde985"
FALLBACK = "ParallelHostFallback.json"
FALLBACK_PIN = "e2350bb63a9840c6f9b8e35476e64ef446be28f83af9a2ef9e5f3a9e9a04f7af"
REQUEST_PIN = "6d3bb0dec8703fb586f882ca6e5c4730c9767cf109838da79929c28f0f038187"
STAGE_FILES = {
    "BundleOps.py": "7ab4857fab931ec588e713d2a7c2a3ec0ee761a949b0dcef4ca0c03574559a8e",
    "Manifest.json": "cce9a3f644c8e62d1179923bb44877e4b6e0d5d5b61b950a56c8510d4a13aa43",
    "CopyStatus.ps1": "00475377db9d761bfb1c212fd547e10e24683a1cf33fe57af128bf9f2ad2aa34",
    "Old/GuardCombined.py": research.ORIGINAL,
    "Reclassification.json": REQUEST_PIN,
}
MODULES = {
    "HostJournal.py": "2a5de0045face01737a0440517c054b464f74a7650d580dd827b8c68e4d37b2e",
    "HostReclassify.py": "69088e42cd96155f71e334f75b2f45ef65e1a5ada02c4d8b9adccd9846652c4a",
    "HostRecovery.py": "ce01094c591a2e041352d3fd478f978e4a9daf64af027b9892012035b76ea78a",
    "KnownWer.py": "9109f3d81528bf1a6e16af74742df0255a753ae9569a0e2008215a9ddaa0cc51",
    "MemoryAdmission.py": "4b3e7aab586a53267a09a33e4ca9c602d7054781f7ccb6622d27d6792fb8fd99",
    "ParallelHost.py": "bf85e6609bcad7f72d2efa150b2c5188b432fb816746c497758655cbe0a0450e",
    "WerEvents.ps1": "195538264f163c8d87fadfed4c80689719bb6844324917b2d7082d3e3ff1f061",
    "SuccessfulStartup.py": "3e1ce8e88d6aa61fa69ab6cc0da73c034c4077a2443de0964507f74ea0917821",
}
# The reviewed stage holds the first-install modules; later module bytes come from this pinned checkout.
STAGED_MODULES = {
    **{name: pin for name, pin in MODULES.items() if name != "SuccessfulStartup.py"},
    "HostReclassify.py": "16242d7156ebf702fb1e36ec1ed9db72a49b5716413154efe65b5bcb97d30122",
    "HostRecovery.py": "cd11f971f661655c9dfe9c98818b3b5c435c21da9996d06408b7231c769c2a54",
    "KnownWer.py": "8b97a644cf9e581afe362d5d7dc44a92e55b98d796d1f742d0848c00ea1fd449",
}
# Upgrades start only from these exact live installs, so every replaced guard and module is known bytes.
INSTALLS = {
    "6190fe6804d252f1796cd73017b4227fd06b20d353822d4fda311f019957c45d": STAGED_MODULES,
    "6dfca68ade2d652c41fd2492701d98586b985097ce5047aad1a91084ce076b5a":
        {**STAGED_MODULES, "KnownWer.py": "9b61cf28d7c705290b16ee8cee9d089f23089cc905fb1780c24b9324899716c2"},
    "27036106a41f68f10b9690e89b4b435b754bf86155572f9033b5fdaa33540c33": {
        **{name: pin for name, pin in MODULES.items() if name != "SuccessfulStartup.py"},
        "HostRecovery.py": "7fc673c214617c074f9ae26f30fde11b8db870bd076555dfb4664609603dd912",
        "HostReclassify.py": "a838e01b47dc96a45af3b7de8d968a01ecf4216b6b8b71980a76bbc1543d017f",
    },
    "49d80caca1cec01b1e04c54750786c07ede540c1b4a645bdc8fb54995fc8a281": MODULES,
    "b21923653cca77c5eba08af299e189fd1e2ada1d9a5234f7f682cd49d3606131": {
        **MODULES,
        "HostReclassify.py": "a838e01b47dc96a45af3b7de8d968a01ecf4216b6b8b71980a76bbc1543d017f",
        "HostRecovery.py": "8acae1fa3abb2262d9e73ccfb4fed9e637087c981725568606791281be93d28a",
    },
}
SOURCE = Path(__file__).resolve().parent.parent
RECOVERY_KINDS = ("clean_batch_recovery", "measured_recovery", "historical_host_reclassification")
EVIDENCE_PREFIXES = ("Evidence/Run11/", "Evidence/Run13/", "Evidence/WER/")


def share_read(path):
    import win32con
    import win32file

    research.require(path.resolve(strict=True) == path.absolute(), f"path custody changed: {path}")
    handle = win32file.CreateFile(
        str(path), win32con.GENERIC_READ,
        win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
        None, win32con.OPEN_EXISTING, win32con.FILE_FLAG_SEQUENTIAL_SCAN, None,
    )
    try:
        return win32file.ReadFile(handle, win32file.GetFileSize(handle))[1]
    finally:
        handle.Close()


def checked(path, expected):
    raw = share_read(path)
    research.require(research.digest(raw) == expected, f"bytes changed: {path}")
    return raw


def stage_for(runtime):
    return runtime / research.STAGE.relative_to(LIVE)


def evidence_pins(manifest):
    return {name: pin for name, pin in manifest["bundle_files"].items() if name.startswith(EVIDENCE_PREFIXES)}


def stage_inputs(stage):
    pins = {**STAGE_FILES, **{f"Files/{name}": pin for name, pin in STAGED_MODULES.items()}}
    raws = {name: checked(stage / name, pin) for name, pin in pins.items()}
    manifest = json.loads(raws["Manifest.json"])
    research.require(manifest["candidate_pin"] == research.PIN, "stage source pin changed")
    evidence = evidence_pins(manifest)
    actual = {
        file.relative_to(stage).as_posix()
        for prefix in EVIDENCE_PREFIXES
        for file in (stage / prefix).rglob("*") if not file.is_dir()
    }
    research.require(actual == set(evidence), "reviewed evidence roster changed")
    for name, pin in evidence.items():
        checked(stage / name, pin)
    return raws


def baseline_inputs(runtime):
    pins = {
        "CombinedDeployment.json": research.CONFIG,
        "ParallelHost.py": research.POLICY,
        "MemoryAdmission.py": MODULES["MemoryAdmission.py"],
        f"{research.ROUTINE_HOST}.json": research.ROUTINE_HOST,
        FALLBACK: FALLBACK_PIN,
    }
    raws = {name: checked(runtime / name, pin) for name, pin in pins.items()}
    config = json.loads(raws["CombinedDeployment.json"])
    for row in config["generated_host_policy"].values():
        checked(runtime.parent / Path(row["path"]).name, row["sha256"])
    return config, raws[FALLBACK]


def render(original, modules=MODULES, fresh_discovery=True):
    research.require(research.digest(original) == BASE_GUARD, "research-default guard drift")
    text = original.decode()
    text = research.replace_once(text, "from ParallelHost import ParallelHost\n", "")
    init = f"""recovery=guard/{BUNDLE!r}
module_dir=recovery/'Modules'
module_pins={modules!r}
if (module_dir.resolve(strict=True)!=module_dir.absolute()
        or {{path.name for path in module_dir.iterdir()}}!=set(module_pins)):
    raise ValueError('recovery module roster changed')
for name,expected in module_pins.items():
    path=module_dir/name
    if path.resolve(strict=True)!=path.absolute() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError('recovery module bytes changed: '+name)
sys.dont_write_bytecode=True
sys.path.insert(0,str(module_dir))
try:
    from ParallelHost import ParallelHost
finally:
    sys.path.remove(str(module_dir))
recovery_state=recovery/'State'
fallback=recovery_state/{FALLBACK!r}
journal=recovery_state/'ParallelHostFallbackJournal'
def recovery_read(path):
    if path.resolve(strict=True)!=path.absolute():
        raise ValueError('recovery journal path changed')
    return path.read_bytes()
fallback_pin=hashlib.sha256(recovery_read(fallback)).hexdigest()
for expected in ({FALLBACK_PIN!r},fallback_pin):
    if hashlib.sha256(recovery_read(journal/(expected+'.json'))).hexdigest()!=expected:
        raise ValueError('recovery journal bytes changed')
host_policy=ParallelHost(deployment['generated_host_policy'],recovery_state)
"""
    text = research.replace_once(text, "host_policy=ParallelHost(deployment['generated_host_policy'],guard)\n", init)
    observer = """
def observe_recovery(free_bytes):
    fresh_entries=[entry for entry in entries
                   if entry.get('capture_host',entry.get('generated_host'))==entry.get('generated_host')]
    try:
        host_policy.observe(fresh_entries,free_memory_bytes=free_bytes,budget=deployment['memory_admission'])
    except Exception as error:
        state['host_observe_error']={'at':now(),'error':repr(error)}
        return
    state.pop('host_observe_error',None)

"""
    text = research.replace_once(text, "def prepare_next(", observer + "def prepare_next(")
    measurement = "int(next(iter(wmi.ExecQuery('SELECT FreePhysicalMemory FROM Win32_OperatingSystem'))).FreePhysicalMemory)*1024"
    text = research.replace_once(text, f"    host_policy.observe(entries)\n    free_bytes={measurement}",
                                 f"    free_bytes={measurement}\n    observe_recovery(free_bytes)")
    text = research.replace_once(text, "        host_policy.observe(entries)\n", f"        observe_recovery({measurement})\n")
    if fresh_discovery:
        # The single routine SOLIDWORKS ran discovery at a third of the fresh ladder's rate on this host, so the
        # operator moved discovery cohorts onto the same measured fresh host as qualification and holdout.
        start = text.index("def successor_inputs(")
        end = text.index("def prepare_next(", start)
        text = text[:start] + ("def successor_inputs(mode, fresh_path, fresh_record):\n"
                               "    return root,pin,fresh_path,fresh_record\n\n") + text[end:]
        # A cohort already sealed on the routine host keeps one SOLIDWORKS until it ends; its queue must not hold
        # back a fresh cohort that memory admission can run beside it.
        fresh = ("entry.get('capture_host',entry.get('generated_host'))==entry.get('generated_host')")
        text = research.replace_once(
            text, "            pending=sum(entry['counts']['capture_pending'] for entry in entries if not entry['settled'])\n",
            f"            pending=sum(entry['counts']['capture_pending'] for entry in entries if not entry['settled'] and {fresh})\n")
        text = research.replace_once(
            text, "native_pending=sum(entry['counts']['capture_pending'] for entry in entries if entry['name'] in children)",
            f"native_pending=sum(entry['counts']['capture_pending'] for entry in entries if entry['name'] in children and {fresh})")
    compile(text, "GuardCombined.py", "exec")
    return text.encode()


def archived_pointer(path):
    raw = share_read(path)
    pin = research.digest(raw)
    checked(path.parent / (path.stem + "Journal") / (pin + ".json"), pin)
    return raw


def inspect_payload(payload, published=None, modules=MODULES):
    research.require(payload.resolve(strict=True) == payload.absolute(), "recovery payload custody changed")
    published = payload if published is None else published
    module_dir = payload / "Modules"
    research.require({path.name for path in module_dir.iterdir()} == set(modules), "recovery module roster changed")
    for name, pin in modules.items():
        checked(module_dir / name, pin)
    original = checked(payload / "GuardBefore.py", BASE_GUARD)
    state = payload / "State"
    raw = archived_pointer(state / FALLBACK)
    current = json.loads(raw)
    node = current
    seen = set()
    journal = state / "ParallelHostFallbackJournal"
    while True:
        previous = node["previous_sha256"]
        research.require(len(previous) == 64 and all(char in "0123456789abcdef" for char in previous)
                         and previous not in seen, "invalid recovery history digest")
        seen.add(previous)
        prior = json.loads(checked(journal / (previous + ".json"), previous))
        research.require(node["history"] == [prior], "recovery history changed")
        if previous == FALLBACK_PIN:
            research.require(node["kind"] == "historical_host_reclassification", "missing Run13 reclassification")
            research.require([(drop["cohort"], drop["kind"]) for drop in node["reclassified_drops"]] ==
                             [("Run13", "known_signature_retry"), ("Run11", "non_exit_startup_observation")],
                             "reviewed classifications changed")
            event = node["reclassified_drops"][0]["proof"]["event"]
            recorded = Path(event["path"])
            # A private copy of the live payload keeps the live publication path in its recorded proof.
            research.require(recorded.parent in (published / "State/ParallelHostWer", LIVE / BUNDLE / "State/ParallelHostWer")
                             and recorded.name == event["sha256"] + ".xml", "WER archive path changed")
            checked(state / "ParallelHostWer" / recorded.name, event["sha256"])
            break
        node = prior
    progress = state / "ParallelHostProgress.json"
    if progress.exists():
        archived_pointer(progress)
    return original, current


def reclassify(payload, runtime, free_bytes, request):
    sys.path.insert(0, str(payload / "Modules"))
    import HostReclassify
    from KnownWer import Record
    import ParallelHost

    config, fallback = baseline_inputs(runtime)
    if runtime != LIVE:
        # Keep the original JSON and its path-bearing records byte-exact in the replay.
        read_host = ParallelHost.ReadHost
        read_regular = HostReclassify.ReadRegular
        host_paths = {Path(row["path"]): runtime.parent / Path(row["path"]).name
                      for row in config["generated_host_policy"].values()}

        def read_copy(record):
            return read_host(dict(record, path=str(host_paths[Path(record["path"])])))

        def read_evidence(path):
            return read_regular(host_paths.get(Path(path), path))

        ParallelHost.ReadHost = read_copy
        HostReclassify.ReadRegular = read_evidence

    state = payload / "State"
    path = state / FALLBACK
    write(path, fallback)
    policy = ParallelHost.ParallelHost(config["generated_host_policy"], state)
    budget = config["memory_admission"]
    research.require(HostReclassify.ProjectMemory(free_bytes, 1, budget)["admitted"],
                     "measured memory does not admit a serial worker")
    transition = policy.reclassify(Record(request), free_memory_bytes=free_bytes, budget=budget)
    selected, _ = policy.select(free_memory_bytes=free_bytes, budget=budget)
    research.require(selected is not None, "measured memory admits no rung after reclassification")
    # Publish the proof under the final path before exposing the new directory to the guard.
    event = transition["reclassified_drops"][0]["proof"]["event"]
    copied_event = Path(event["path"])
    event["path"] = str(runtime / BUNDLE / copied_event.relative_to(payload))
    if runtime != LIVE:
        transition["reclassification_receipt"]["path"] = str(runtime / BUNDLE / request.name)
    journal = state / "ParallelHostFallbackJournal"
    provisional_pin = research.digest(path.read_bytes())
    (journal / (provisional_pin + ".json")).unlink()
    raw = json.dumps(transition, indent=2, allow_nan=False).encode()
    write(journal / (research.digest(raw) + ".json"), raw)
    research.publish(path, raw, provisional_pin)


def write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def build_payload(runtime, original, free_bytes, stage_raws):
    payload = runtime / BUNDLE
    with tempfile.TemporaryDirectory(prefix=".KnownStartupRecovery-", dir=runtime) as scratch:
        temp = Path(scratch) / BUNDLE
        (temp / "Modules").mkdir(parents=True)
        (temp / "State").mkdir()
        for name in MODULES:
            write(temp / "Modules" / name, stage_raws[f"Files/{name}"] if MODULES[name] == STAGED_MODULES.get(name)
                  else checked(SOURCE / name, MODULES[name]))
        write(temp / "GuardBefore.py", original)
        stage = stage_for(runtime)
        request = stage / "Reclassification.json"
        if runtime != LIVE:
            proposal = json.loads(stage_raws["Reclassification.json"])
            for drop in proposal["drops"]:
                for key in ("lifetime", "schedule", "report", "event"):
                    if key in drop:
                        physical = stage / Path(drop[key]["path"]).relative_to(research.STAGE)
                        drop[key]["path"] = str(physical)
            request = temp / "ReplayProposal.json"
            write(request, json.dumps(proposal).encode())
        command = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
                   "from KnownRecoveryDefault import reclassify; "
                   "reclassify(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]), Path(sys.argv[5]))")
        subprocess.run([sys.executable, "-I", "-B", "-c", command, str(Path(__file__).parent),
                        str(temp), str(runtime), str(free_bytes), str(request)], check=True, timeout=60)
        inspect_payload(temp, published=payload)
        temp.rename(payload)


def inspect(runtime):
    stage_raws = stage_inputs(stage_for(runtime))
    baseline_inputs(runtime)
    raw = share_read(runtime / "GuardCombined.py")
    pin = research.digest(raw)
    research.require(pin in (BASE_GUARD, research.RECOVERY_GUARD), "unexpected guard bytes")
    payload = runtime / BUNDLE
    if payload.exists() or payload.is_symlink() or payload.is_junction():
        original, state = inspect_payload(payload)
    else:
        research.require(pin == BASE_GUARD, "active recovery payload missing")
        original, state = raw, None
    patched = render(original)
    research.require(research.digest(patched) == research.RECOVERY_GUARD, "recovery guard pin changed")
    return pin, original, patched, state, stage_raws


# restore must not depend on the recovery payload or stage evidence it may be recovering from
def restore_baseline(runtime):
    original = research.render(runtime, research.LIVE / (research.ROUTINE_HOST + ".json"),
                               research.checked(research.BACKUP, research.ORIGINAL))
    research.require(research.digest(original) == BASE_GUARD, "rebuilt research-default guard differs")
    research.require(research.digest(render(original)) == research.RECOVERY_GUARD, "recovery guard pin changed")
    for name, pin in (("CombinedDeployment.json", research.CONFIG), ("ParallelHost.py", research.POLICY),
                      (FALLBACK, FALLBACK_PIN)):
        checked(runtime / name, pin)
    pin = research.digest(share_read(runtime / "GuardCombined.py"))
    research.require(pin in (BASE_GUARD, research.RECOVERY_GUARD, *INSTALLS), "unexpected guard bytes")
    return pin, original


# Replace the changed modules under an install that has already run, keeping its state and journal, then
# reclassify the recorded drops whose exits now match a known startup signature. Modules are published before the
# guard, so an interrupted upgrade leaves a guard that refuses to start until the upgrade is repeated.
def upgrade(runtime, free_bytes):
    research.require(free_bytes is not None, "upgrade requires measured memory")
    stage_inputs(stage_for(runtime))
    baseline_inputs(runtime)
    guard = runtime / "GuardCombined.py"
    pin = research.digest(share_read(guard))
    research.require(pin in (*INSTALLS, research.RECOVERY_GUARD), "upgrade requires a known recovery guard")
    if pin == research.RECOVERY_GUARD:
        return
    previous = INSTALLS[pin]
    payload = runtime / BUNDLE
    module_dir = payload / "Modules"
    names = {path.name for path in module_dir.iterdir()}
    research.require(set(previous) <= names <= set(MODULES), "recovery module roster changed")
    present = {name: research.digest(share_read(module_dir / name)) for name in names}
    research.require(all(present[name] in (previous.get(name), MODULES[name]) for name in present),
                     "recovery module bytes changed")
    original, _ = inspect_payload(payload, modules=present)
    research.require(research.digest(render(original, previous, fresh_discovery=False)) == pin,
                     "previous recovery guard pin changed")
    for name in MODULES:
        if present.get(name) != MODULES[name]:
            research.publish(module_dir / name, checked(SOURCE / name, MODULES[name]), previous.get(name))
    command = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
               "from KnownRecoveryDefault import reclassify_drops; "
               "reclassify_drops(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]))")
    subprocess.run([sys.executable, "-I", "-B", "-c", command, str(Path(__file__).parent),
                    str(payload), str(runtime), str(free_bytes)], check=True, timeout=600)
    original, _ = inspect_payload(payload)
    patched = render(original)
    research.require(research.digest(patched) == research.RECOVERY_GUARD, "recovery guard pin changed")
    research.publish(guard, patched, pin)


def startup_exit(life):
    return life.get("failure") and life.get("unexpected_native_exit") is True and life.get("attached") is None


def reclassify_drops(payload, runtime, free_bytes):
    sys.path.insert(0, str(payload / "Modules"))
    import HostJournal
    from KnownWer import ReadRegular, Record
    import ParallelHost

    config, _ = baseline_inputs(runtime)
    state = payload / "State"
    policy = ParallelHost.ParallelHost(config["generated_host_policy"], state)
    drops = []
    node = policy.fallback
    # Every recorded drop came from a SOLIDWORKS startup exit; the reclassification checks each handled lifetime.
    while node["kind"] not in RECOVERY_KINDS:
        evidence = node.get("evidence", {})
        handled = evidence.get("handled_lifetimes", [])
        if (node["kind"] == "qualifying_exit" and evidence.get("lifetime_sha256")
                and evidence.get("lifetime", "") + "#" + evidence["lifetime_sha256"] in handled):
            # A drop whose evidence has moved stays a drop; refusing it here keeps the upgrade from stranding.
            try:
                proven = (all(Record(item.rsplit("#", 1)[0])["sha256"] == item.rsplit("#", 1)[1]
                              and startup_exit(json.loads(ReadRegular(Path(item.rsplit("#", 1)[0]))))
                              for item in handled)
                          and Record(evidence["schedule"])["sha256"] == evidence["schedule_sha256"])
            except (OSError, ValueError):
                proven = False
            if proven:
                drops.append(dict(lifetime=Record(evidence["lifetime"]), schedule=Record(evidence["schedule"]),
                                  classification="ignored_startup_exit"))
        node = node["history"][0]
    if not drops:
        return
    request = dict(kind="historical_host_reclassification", owner="known startup recovery upgrade",
                   reason="SOLIDWORKS startup exits are random and retried; the operator ruled they never lower the rung",
                   previous_sha256=research.digest(ReadRegular(policy.receipt)), drops=drops)
    path = HostJournal.Archive(state / "Reclassifications", json.dumps(request, indent=2, allow_nan=False).encode())
    policy.reclassify(Record(path), free_memory_bytes=free_bytes, budget=config["memory_admission"])


def operate(runtime, action, free_bytes=None):
    if action in ("restore", "verify-restored"):
        pin, original = restore_baseline(runtime)
        if action == "restore" and pin != BASE_GUARD:
            research.publish(runtime / "GuardCombined.py", original, pin)
        pin, _ = restore_baseline(runtime)
        research.require(pin == BASE_GUARD, "recovery is still active")
        return dict(installed=False, guard_sha256=pin, legacy_fallback_sha256=FALLBACK_PIN)
    if action == "upgrade":
        upgrade(runtime, free_bytes)
        action = "verify"
    pin, original, patched, state, stage_raws = inspect(runtime)
    guard = runtime / "GuardCombined.py"
    if action == "activate" and pin == BASE_GUARD:
        research.require(free_bytes is not None, "activation requires measured memory")
        if state is None:
            build_payload(runtime, original, free_bytes, stage_raws)
        else:
            research.require(state["kind"] == "historical_host_reclassification"
                             and not (runtime / BUNDLE / "State/ParallelHostProgress.json").exists(),
                             "retained state has run; a new activation requires review")
            research.require(any(free_bytes >= row["required_bytes"] for row in state["memory_admission"]
                                 if row["workers"] > 1),
                             "measured memory does not admit a retained recovery rung")
        inspect(runtime)
        research.publish(guard, patched, BASE_GUARD)
    elif action == "restore" and pin == research.RECOVERY_GUARD:
        research.publish(guard, original, research.RECOVERY_GUARD)
    new_pin, _, _, state, _ = inspect(runtime)
    if action == "verify-restored":
        research.require(new_pin == BASE_GUARD, "recovery is still active")
    return dict(installed=new_pin == research.RECOVERY_GUARD, guard_sha256=new_pin,
                legacy_fallback_sha256=FALLBACK_PIN, recovery_state=state and {
                    "path": str(runtime / BUNDLE / "State" / FALLBACK),
                    "kind": state["kind"], "selected": state["selected"],
                })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "activate", "upgrade", "restore", "verify-restored"))
    action = parser.parse_args().action
    research.source_check()
    if action in ("verify", "verify-restored"):
        print(json.dumps(operate(LIVE, action), indent=2))
        return
    research.require(__debug__, "optimized Python skips existing boundary checks")
    stage_inputs(research.STAGE)
    sys.path.insert(0, str(research.STAGE))
    import BundleOps

    with BundleOps.custody(candidate=False):
        stop = json.loads(share_read(LIVE / "Stop.json"))
        research.require(stop["reason"] == BundleOps.DRAIN_REASON
                         and stop["candidate"] in BundleOps.MANIFEST["accepted_stop_candidates"],
                         "stop ownership changed")
        result = operate(LIVE, action, BundleOps.memory() if action in ("activate", "upgrade") else None)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
