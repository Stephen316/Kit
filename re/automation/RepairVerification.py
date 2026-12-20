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
INSTALL = Path(r"C:\Program Files\SOLIDWORKS Corp")
CAPTURE = "re/automation/CaptureTools/"
INSERT_RECIPES = CAPTURE + "Catalogue/Recipes/FeatureInsertRecipes.json"
COVERAGE_SOURCES = {
    INSERT_RECIPES,
    INSERT_RECIPES.removesuffix(".json") + ".py",
    CAPTURE + "Catalogue/SolidWorks/Programs/FeatureInsertProgram.cs",
    CAPTURE + "Catalogue/SolidWorks/CheckFeatureInsert.py",
}
API_DOCS = Path("D:/KitRuns/SW-AUTO-PIPELINE/SwApiHelp")
REQUIRED_DOCUMENTS = ("Documentation/Reference/Operations", "re/Playbook")
COAUTHOR = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def Git(root, *args, check=True):
    return subprocess.run(["git", "-c", "core.longpaths=true", "-C", root, *args], check=check, capture_output=True,
                          text=True, encoding="utf-8", timeout=1800 if args[:2] in (("worktree", "add"), ("worktree", "remove"),
                                                         ("sparse-checkout", "set"), ("checkout", "--quiet")) else 180)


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
def Worktree(repo, parent, prefix, revision, paths=()):
    parent.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=parent, prefix=prefix + "-"))
    try:
        options = ["--no-checkout"] if paths else []
        Git(repo, "worktree", "add", "--quiet", "--detach", *options, str(root), Sha(revision))
        try:
            if paths:
                Git(root, "sparse-checkout", "set", "--cone", "--", *paths)
                Git(root, "checkout", "--quiet", "--detach", Sha(revision))
            elif Git(root, "config", "--get", "core.sparseCheckout", check=False).stdout.strip() == "true":
                Git(root, "sparse-checkout", "add", "--", *REQUIRED_DOCUMENTS)
            yield root
        finally:
            Git(repo, "worktree", "remove", "--force", str(root))
    finally:
        if root.is_dir() and not any(root.iterdir()):
            root.rmdir()


def ReaderAllowed(path):
    file = Path(path)
    return (path.startswith("src/convert/adapters/solidworks/") and file.suffix == ".py"
            and "Writing" not in file.parts and not file.name.startswith("Write"))


def Allowed(path):
    capture = "re/automation/CaptureTools/"
    catalogue = capture + "Catalogue/SolidWorks/"
    file = Path(path)
    compiled = (path == capture + "SolidWorksAuthoring/SolidWorksCapture.cs"
                or path in {catalogue + name + ".cs" for name in ("ConfiguredCapture", "SolidOwner", "AttachDiagnostics")}
                or (file.parent.as_posix() in {catalogue + "Reference", catalogue + "Programs"} and file.suffix == ".cs"))
    return (compiled or (path.startswith(capture) and file.suffix == ".py")
            or (path.startswith("re/automation/") and file.name.startswith("Check") and file.suffix == ".py"))


def Stage(root, base, allowed=Allowed, recipes=()):
    if Git(root, "rev-parse", "HEAD").stdout.strip() != base:
        raise ValueError("agent changed the worktree revision")
    if Git(root, "ls-files", "--others", "--ignored", "--exclude-standard").stdout:
        raise ValueError("agent left ignored worktree files")
    Git(root, "add", "--all", "--")
    ValidateDiff(root, base, "--cached", allowed=allowed)
    General(root, base, recipes)
    Git(root, "diff", "--cached", "--check", base)


# a repair must fix the shared mechanism, so naming one of its own recipes in new code marks a special case
def General(root, base, recipes, data=()):
    if not recipes:
        return
    paths = [":(exclude,literal)" + path for path in data]
    added = [line[1:] for line in Git(root, "diff", "--cached", "-U0", base, "--", *paths).stdout.splitlines()
             if line.startswith("+") and not line.startswith("+++")]
    named = sorted({recipe for recipe in recipes for line in added
                    if re.search(r"""["']""" + re.escape(recipe) + r"""["']""", line)})
    if named:
        raise ValueError("repair special-cases recipes instead of fixing the shared mechanism: " + ", ".join(named))


def ValidateDiff(root, *refs, allowed=Allowed):
    raw = Git(root, "diff", "--raw", "--no-renames", "-z", *refs, "--").stdout.rstrip("\0")
    if not raw:
        raise ValueError("empty repair diff")
    rows = raw.split("\0")
    for metadata, path in zip(rows[::2], rows[1::2], strict=True):
        modes = metadata[1:].split()[:2]
        if not allowed(path) or set(modes) - {"000000", "100644", "100755"}:
            raise ValueError(f"repair path or mode is outside scope: {path}")


def CoverageAllowed(path):
    return path in COVERAGE_SOURCES


def CoverageAdded(before, after, types):
    if not isinstance(after, dict) or before.keys() != after.keys() or any(
        before[key] != after[key] for key in before.keys() - {"recipes"}
    ):
        raise ValueError("coverage must preserve the recipe catalogue schema")
    old = {row["id"]: row for row in before["recipes"]}
    new = {row["id"]: row for row in after["recipes"]}
    if len(new) != len(after["recipes"]) or any(new.get(key) != row for key, row in old.items()):
        raise ValueError("coverage must preserve existing recipes and use unique IDs")
    added = new.keys() - old.keys()
    if not added or any(new[key]["type"] not in types for key in added):
        raise ValueError("coverage must add recipes targeting uncovered types in its family")
    return [row for row in after["recipes"] if row["id"] in added]


def CoverageRecipes(root, base, types):
    before = json.loads(Git(root, "show", f"{base}:{INSERT_RECIPES}").stdout)
    after = Read(root / INSERT_RECIPES)
    added = CoverageAdded(before, after, types)
    ids = json.loads(CapturePython(root, "-c", """
import json
from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders

print(json.dumps(sorted(KRecipeBuilders)))
"""))
    General(root, base, ids, data=(INSERT_RECIPES,))
    return sorted(row["id"] for row in added)


def CapturePython(root, *args):
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    env["PYTHONPATH"] = str(root / "re/automation")
    run = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=root, env=env,
                         capture_output=True, text=True, timeout=300)
    if run.returncode:
        raise ValueError("capture verification failed:\n" + run.stdout + run.stderr)
    return run.stdout.strip()


def CoverageChecks(root, temporary, args, recipes):
    CapturePython(root, "-c", """
import sys
from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import load_builders
from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

loaded = load_builders()
for recipe in sys.argv[1:]:
    if KRecipeBuilders.get(recipe) != loaded[recipe]:
        raise ValueError(f"insert recipe is shadowed in the registry: {recipe}")
    ValidateSolid(dict(recipe=recipe))
""", *recipes)
    output = temporary / "CoveragePreflight.json"
    options = ["--swconst", args.interop / "SolidWorks.Interop.swconst.dll"] if args.interop else []
    CapturePython(root, root / CAPTURE / "Preflight.py", "--api-docs", args.api_docs, "--output", output, *options)
    counts = Read(output)["counts"]
    if counts["errors"] != 0:
        raise ValueError(f"coverage preflight errors: {counts['errors']}")
    return dict(recipes_loaded=len(recipes), preflight=counts, compile=Compile(root, temporary, args.interop))


def Compile(root, temporary, interop=None):
    if interop is None:
        candidates = sorted(INSTALL.glob("SOLIDWORKS*/api/redist"))
        interop = next((p for p in candidates if all((p / f"SolidWorks.Interop.{n}.dll").is_file()
                                                     for n in ("sldworks", "swconst"))), None)
    if interop is None:
        raise ValueError("matching SOLIDWORKS interop references are unavailable")
    sources = CAPTURE + "Catalogue/SolidWorks/"
    sweep = Git(root, "diff", "--name-only", "HEAD", "--", sources + "Programs/SweepInsert.cs",
                sources + "CheckSweepSources.py").stdout.strip()
    script = "SweepCompatibility.ps1" if sweep else "CompileCheck.ps1"
    # the capture workers compile through Add-Type, so the gate runs that same route rather than csc
    compiler = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                               str(root / CAPTURE / script),
                               "-InteropAssembly", str(interop / "SolidWorks.Interop.sldworks.dll")],
                              capture_output=True, text=True, timeout=300)
    if compiler.returncode or "compiled" not in compiler.stdout.splitlines():
        raise ValueError("C# compilation failed:\n" + compiler.stdout + compiler.stderr)
    if sweep:
        evidence = temporary / "SweepCompatibility.jsonl"
        evidence.write_text(compiler.stdout, encoding="utf-8")
        if CapturePython(root, root / "re/automation/SweepCompatibility.py", evidence) != "compatible":
            raise ValueError("sweep compatibility replay incomplete")
    return "compiled"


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


def Compare(baseline, candidate, recipes, count, *, coverage=False):
    if baseline.keys() != candidate.keys() or len(candidate) != count:
        raise ValueError("checker replay changed the measurement roster")
    for path, (recipe, before) in baseline.items():
        new_recipe, after = candidate[path]
        if recipe != new_recipe or (before != after and
           (before[0] == "passed" or (recipe not in recipes and after[0] != "passed"))):
            raise ValueError(f"checker regression in {recipe}: {path}: {before} -> {after}")
    passed = sum(row[1][0] == "passed" for row in candidate.values())
    if not coverage and not any(row[1][0] == "passed" for row in baseline.values()):
        raise ValueError("owner repair replay has no passing measurements in the baseline")
    return passed
