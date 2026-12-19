import json
import os
import re
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from RepairTickets import Read

ROOT = Path(__file__).resolve().parents[2]
WORKTREES = Path("D:/KitRuns/SW-AUTO-PIPELINE/RepairWorktrees")
OWNER = "codex/sw-owner-evidence"
CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
INSTALL = Path(r"C:\Program Files\SOLIDWORKS Corp")


def Git(root, *args, check=True):
    return subprocess.run(["git", "-c", "core.longpaths=true", "-C", root, *args], check=check, capture_output=True,
                          text=True, encoding="utf-8", timeout=180)


def Sha(value):
    if not re.fullmatch(r"[a-f0-9]{40}", value):
        raise ValueError(f"expected full git revision: {value}")
    return value


def Log(repairs, message):
    with (repairs / "Dispatch.log").open("a", encoding="utf-8") as stream:
        stream.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + message + "\n")


@contextmanager
def Lock(path):
    import msvcrt

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def Worktree(repo, parent, prefix, revision):
    parent.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=parent, prefix=prefix + "-"))
    try:
        Git(repo, "worktree", "add", "--quiet", "--detach", str(root), Sha(revision))
        try:
            yield root
        finally:
            Git(repo, "worktree", "remove", "--force", str(root))
    finally:
        if root.is_dir():
            root.rmdir()


def Allowed(path):
    capture = "re/automation/CaptureTools/"
    catalogue = capture + "Catalogue/SolidWorks/"
    file = Path(path)
    compiled = (path == capture + "SolidWorksAuthoring/SolidWorksCapture.cs"
                or path in {catalogue + name + ".cs" for name in ("ConfiguredCapture", "SolidOwner", "AttachDiagnostics")}
                or (file.parent.as_posix() in {catalogue + "Reference", catalogue + "Programs"} and file.suffix == ".cs"))
    return (compiled or (path.startswith(capture) and file.suffix == ".py")
            or (path.startswith("re/automation/") and file.name.startswith("Check") and file.suffix == ".py")
            or (path.startswith("src/convert/adapters/solidworks/") and file.suffix == ".py")
            or path == "re/automation/SolidworksReader.py")


def Stage(root, base):
    if Git(root, "rev-parse", "HEAD").stdout.strip() != base:
        raise ValueError("agent changed the worktree revision")
    if Git(root, "ls-files", "--others", "--ignored", "--exclude-standard").stdout:
        raise ValueError("agent left ignored worktree files")
    Git(root, "add", "--all", "--")
    ValidateDiff(root, base, "--cached")
    Git(root, "diff", "--cached", "--check", base)


def ValidateDiff(root, *refs):
    raw = Git(root, "diff", "--raw", "--no-renames", "-z", *refs, "--").stdout.rstrip("\0")
    if not raw:
        raise ValueError("empty repair diff")
    rows = raw.split("\0")
    for metadata, path in zip(rows[::2], rows[1::2], strict=True):
        modes = metadata[1:].split()[:2]
        if not Allowed(path) or set(modes) - {"000000", "100644", "100755"}:
            raise ValueError(f"repair path or mode is outside scope: {path}")


def Compile(root, temporary, interop=None):
    if interop is None:
        candidates = sorted(INSTALL.glob("SOLIDWORKS*/api/redist"))
        interop = next((p for p in candidates if all((p / f"SolidWorks.Interop.{n}.dll").is_file()
                                                     for n in ("sldworks", "swconst"))), None)
    if interop is None:
        raise ValueError("matching SOLIDWORKS interop references are unavailable")
    capture = root / "re/automation/CaptureTools"
    catalogue = capture / "Catalogue/SolidWorks"
    sources = [capture / "SolidWorksAuthoring/SolidWorksCapture.cs",
               *(catalogue / (name + ".cs") for name in ("ConfiguredCapture", "SolidOwner", "AttachDiagnostics")),
               *sorted(catalogue.glob("Reference/*.cs")), *sorted(catalogue.glob("Programs/*.cs"))]
    references = [interop / f"SolidWorks.Interop.{name}.dll" for name in ("sldworks", "swconst")]
    references.extend(CSC.parent / (name + ".dll") for name in ("System.Core", "System.Numerics", "System.Web.Extensions"))
    compiler = subprocess.run([CSC, "-nologo", "-target:library", "-out:" + str(temporary / "Capture.dll"),
                               *("-reference:" + str(path) for path in references), *sources],
                              capture_output=True, text=True, timeout=180)
    if compiler.returncode:
        raise ValueError("C# compilation failed:\n" + compiler.stdout + compiler.stderr)


def Snapshot(output, path):
    count = 0
    with path.open("w", encoding="utf-8") as stream:
        for measurement in sorted(output.rglob("measurements.json")):
            if output / "Repairs" in measurement.parents:
                continue
            if measurement.resolve() != measurement.absolute():
                raise ValueError(f"redirected measurement: {measurement}")
            report = Read(measurement)
            if report is None:
                raise ValueError(f"measurement vanished: {measurement}")
            stream.write(json.dumps([measurement.relative_to(output).as_posix(), report]) + "\n")
            count += 1
    if not count:
        raise ValueError("offline gate requires existing measurements")
    return count


REPLAY = """
import json
import sys
from pathlib import Path

root, inputs, output = map(Path, sys.argv[1:])
sys.path[:0] = [str(root / 're/automation'), str(root / 'src')]
from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads

with inputs.open(encoding='utf-8') as source, output.open('w', encoding='utf-8') as result:
    for line in source:
        path, report = json.loads(line)
        recipe = report.get('recipe_id') or path.split('/')[-2]
        try:
            case = report['configured_case']
            recipe = case['recipe']
            observed = report['observations']
            if 'document_reopen' in observed and 'fresh_reopen' not in observed:
                observed = {**observed, 'fresh_reopen': observed['document_reopen']}
            checked = sorted(CheckSolidReads(case, observed))
        except (ValueError, KeyError, IndexError, TypeError, AttributeError, StopIteration) as error:
            recorded = ['rejected', type(error).__name__, str(error)]
        else:
            recorded = ['passed', checked]
        result.write(json.dumps([path, [recipe, recorded]]) + '\\n')
"""


def Replay(root, inputs, result):
    run = subprocess.run([sys.executable, "-IB", "-c", REPLAY, root, inputs, result], cwd=root,
                         capture_output=True, text=True, timeout=600)
    if run.returncode:
        raise ValueError("checker replay failed:\n" + run.stdout + run.stderr)
    with result.open(encoding="utf-8") as stream:
        return dict(json.loads(line) for line in stream)


def Compare(baseline, candidate, recipes, count):
    if baseline.keys() != candidate.keys() or len(candidate) != count:
        raise ValueError("checker replay changed the measurement roster")
    if not any(row[1][0] == "passed" for row in baseline.values()):
        raise ValueError("checker baseline has no passing measurements")
    for path, (recipe, before) in baseline.items():
        new_recipe, after = candidate[path]
        if recipe != new_recipe or (before != after and
           (before[0] == "passed" or (recipe not in recipes and after[0] != "passed"))):
            raise ValueError(f"checker regression in {recipe}: {path}: {before} -> {after}")
    return sum(row[1][0] == "passed" for row in candidate.values())
