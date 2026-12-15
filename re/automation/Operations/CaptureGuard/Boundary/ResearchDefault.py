"""Install the discovery-only host selection on the reviewed December guard."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

LIVE = Path("D:/Cg27A/RuntimeGuard")
STAGE = LIVE / "CeilingRecoveryStage/CombinedPin-c545150cf"
SOURCE = STAGE / "Source"
PIN = "c545150cf6c8a7cf98080f2e6f8b39481c708893"
ORIGINAL = "f86b76044eace02da72f0ab2f968d264c07d6e19a22b311ae15edcc9e21fc78c"
PREVIOUS_RECOVERY_GUARD = 'd626938ccd6c3734ad846053598cda87fafcd61033400bc1968befad3d6a0e5d'
RECOVERY_GUARD = '3ec729a0b1b706dc6cf8534f5cc761fd54a671ccf5e8bdfda271997c62e62e59'
CONFIG = "524cf5d19887b0a952446246e148b4d8939963a96ffa6352c758393c8eb11d46"
POLICY = "d97f9de4c650c1c67003c751a2451852647d2b436127aeddff4a61a033d32671"
ROUTINE_HOST = "43a317b4a8396d9ac7b432d25a20066d2e20d9992e8b769c5913549bd6dd8b91"
BACKUP = STAGE / "Old/GuardCombined.py"
MODULES = SOURCE / "re/automation/Operations/CaptureGuard"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(path, expected):
    require(path.resolve(strict=True) == path.absolute(), f"path custody changed: {path}")
    raw = path.read_bytes()
    require(digest(raw) == expected, f"bytes changed: {path}")
    return raw


def source_check():
    root = SOURCE.as_posix()
    git = ["git", "--no-optional-locks", "-c", f"safe.directory={root}", "-C", root]
    require(subprocess.check_output([*git, "rev-parse", "HEAD"]).decode().strip() == PIN, "source pin changed")
    require(not subprocess.check_output([*git, "status", "--porcelain", "--untracked-files=normal"]), "source changed")


def replace_once(text, before, after):
    require(text.count(before) == 1, "guard integration point changed")
    return text.replace(before, after)


def render(runtime, host, original):
    text = original.decode().replace("\r\n", "\n")
    checkpoint = """
def settled_deployment(deployment, previous):
    if (previous.get('status') != 'settled' or previous.get('source_pin') != deployment['source_pin']
            or previous.get('source_root') != deployment['source_root']):
        raise ValueError('reviewed settled checkpoint required')
    rows=previous['cohorts']
    names=[row['name'] for row in rows]
    if len(set(names)) != len(names) or not {row['name'] for row in deployment['cohorts']}.issubset(names):
        raise ValueError('settled checkpoint lost cohort ownership')
    restored={key:value for key,value in previous.items() if key not in {
        'cohorts','adopted_supervisors','pid','started_at','updated_at','reason','status'}}
    cohorts=[{key:value for key,value in row.items() if key!='adopt_process'} for row in rows]
    return dict(deployment,cohorts=cohorts,restore_state=restored)
deployment=settled_deployment(deployment,ReadStatus(status_path))
"""
    text = replace_once(text, "entries=[{", checkpoint + "\nentries=[{")
    text = replace_once(text, "'settled':False} for entry", "'settled':entry.get('settled',False)} for entry")
    text = replace_once(text, "elif not entry.get('historical') and not entry.get('sealed'):", "elif not entry['settled'] and not entry.get('historical') and not entry.get('sealed'):")
    text = replace_once(text, "entry['settled']=entry.get('historical',False)", "entry['settled']=entry['settled'] or entry.get('historical',False)")
    policy = f"""
def successor_inputs(mode, fresh_path, fresh_record):
    if mode != 'discovery':
        return root,pin,fresh_path,fresh_record
    source=pathlib.Path({str(SOURCE)!r})
    expected={PIN!r}
    host=pathlib.Path({str(host)!r})
    if hashlib.sha256(host.read_bytes()).hexdigest()!=host.stem:
        raise ValueError('routine host changed')
    if subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()!=expected or subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=normal']):
        raise ValueError('routine source changed')
    return source,expected,host,dict(path=str(host),sha256=host.stem)

"""
    text = replace_once(text, "def prepare_next(", policy + "def prepare_next(")
    text = replace_once(text, "    default=BuildAuthorPlan", "    cohort_root,cohort_pin,selected_host,actual_host=successor_inputs(mode,selected_host,host_receipt)\n    default=BuildAuthorPlan")
    text = replace_once(text, "catalogue},pin,ModeValue=mode", "catalogue},cohort_pin,ModeValue=mode")
    start = text.index("    command=", text.index("def prepare_next("))
    end = text.index("    with ", start)
    text = text[:start] + text[start:end].replace("str(root/", "str(cohort_root/") + text[end:]
    text = replace_once(text, "subprocess.run(command,cwd=root", "subprocess.run(command,cwd=cohort_root")
    text = replace_once(text, "    entry.update(sealed=True", "    entry.update(source_root=str(cohort_root),source_pin=cohort_pin,capture_host=actual_host)\n    entry.update(sealed=True")
    compile(text, str(runtime / "GuardCombined.py"), "exec")
    return text.encode()


def inspect(runtime):
    source_check()
    config = json.loads(checked(runtime / "CombinedDeployment.json", CONFIG))
    checked(runtime / "ParallelHost.py", POLICY)
    checked(runtime / "MemoryAdmission.py", "4b3e7aab586a53267a09a33e4ca9c602d7054781f7ccb6622d27d6792fb8fd99")
    sys.path.insert(0, str(MODULES))
    from ParallelHost import RoutineHost
    # Derive from every sealed fresh rung using the candidate's actual generator.
    with tempfile.TemporaryDirectory() as work:
        hosts = set()
        for row in config["generated_host_policy"].values():
            checked(Path(row["path"]), row["sha256"])
            path, receipt = RoutineHost(Path(work), row)
            hosts.add(checked(path, receipt["sha256"]))
    require(len(hosts) == 1, "fresh rungs generate different routine owners")
    raw = hosts.pop()
    host = runtime / (digest(raw) + ".json")
    require(digest(raw) == ROUTINE_HOST, "routine host identity changed")
    patched = render(runtime, host, checked(BACKUP, ORIGINAL))
    guard = runtime / "GuardCombined.py"
    require(guard.resolve(strict=True) == guard.absolute(), "guard path changed")
    current = digest(guard.read_bytes())
    require(current in (ORIGINAL, digest(patched), PREVIOUS_RECOVERY_GUARD, RECOVERY_GUARD), "guard drift")
    if host.exists() or current != ORIGINAL:
        checked(host, digest(raw))
    if current in (PREVIOUS_RECOVERY_GUARD, RECOVERY_GUARD):
        from KnownRecoveryDefault import BUNDLE, MODULES, PREVIOUS_MODULES, inspect_payload

        inspect_payload(runtime / BUNDLE, modules=PREVIOUS_MODULES if current == PREVIOUS_RECOVERY_GUARD else MODULES)
    return host, raw, patched, current


def publish(path, raw, previous=None):
    if path.exists() and path.read_bytes() == raw:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temporary = Path(out.name)
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
    try:
        if previous is None:
            try:
                os.link(temporary, path)
            except FileExistsError:
                checked(path, digest(raw))
        else:
            checked(path, previous)
            os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def apply(runtime):
    host, raw, patched, current = inspect(runtime)
    publish(host, raw)
    if current == ORIGINAL:
        publish(runtime / "GuardCombined.py", patched, ORIGINAL)
    return report(runtime)


def restored(runtime):
    checked(runtime / "GuardCombined.py", ORIGINAL)
    return dict(installed=False, guard_sha256=ORIGINAL)


def restore(runtime, backup):
    original = checked(backup, ORIGINAL)
    guard = runtime / "GuardCombined.py"
    patched = render(runtime, runtime / (ROUTINE_HOST + ".json"), original)
    require(guard.resolve(strict=True) == guard.absolute(), "guard path changed")
    if guard.read_bytes() != original:
        checked(guard, digest(patched))
        publish(guard, original, digest(patched))
    return restored(runtime)


def report(runtime):
    host, raw, patched, current = inspect(runtime)
    expected = current if current in (PREVIOUS_RECOVERY_GUARD, RECOVERY_GUARD) else digest(patched)
    return dict(installed=current == expected, guard_sha256=current, expected_sha256=expected,
                routine_host_sha256=digest(raw), source_pin=PIN, mode="discovery", host=str(host))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["verify", "activate", "restore", "verify-restored"])
    args = parser.parse_args()
    if args.action == "verify-restored":
        print(json.dumps(restored(LIVE)))
        return
    if args.action == "verify":
        print(json.dumps(report(LIVE)))
        return
    require(__debug__, "optimized Python skips existing boundary checks")
    checked(STAGE / "BundleOps.py", "7ab4857fab931ec588e713d2a7c2a3ec0ee761a949b0dcef4ca0c03574559a8e")
    checked(STAGE / "Manifest.json", "cce9a3f644c8e62d1179923bb44877e4b6e0d5d5b61b950a56c8510d4a13aa43")
    checked(STAGE / "CopyStatus.ps1", "00475377db9d761bfb1c212fd547e10e24683a1cf33fe57af128bf9f2ad2aa34")
    source_check()
    sys.path.insert(0, str(STAGE))
    import BundleOps
    with BundleOps.custody(candidate=False):
        require((LIVE / "Stop.json").is_file(), "operator stop required")
        stop = json.loads((LIVE / "Stop.json").read_bytes())
        require(stop["reason"] == BundleOps.DRAIN_REASON and stop["candidate"] in BundleOps.MANIFEST["accepted_stop_candidates"], "stop ownership changed")
        if args.action == "restore":
            print(json.dumps(restore(LIVE, BACKUP)))
        else:
            print(json.dumps(apply(LIVE)))


if __name__ == "__main__":
    main()
