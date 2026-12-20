import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path


READER_CLASS = "reader structure"
READER_BRANCH = "codex/sketch-radius-scalars"
EXPLANATIONS = "ReaderRepairExplanations.json"
NATIVE = {".sldprt", ".sldasm", ".slddrw"}


def ReaderPin(args):
    from RepairTickets import Read
    from RepairVerification import Sha

    config = args.registry_config or args.output.parent.parent / "RegistryQualification.json"
    settings = Read(config, {})
    if Path(settings.get("output", "")).resolve() != args.output:
        raise ValueError(f"registry configuration does not name this output: {config}")
    return Path(settings["reader"]).resolve(strict=True), Sha(settings["reader_revision"])


def Freeze(output, snapshot):
    from RepairTickets import Publish, Read

    files = {}

    def copy(path):
        if path.resolve(strict=True) != path.absolute():
            raise ValueError(f"redirected registry evidence: {path}")
        name = path.relative_to(output).as_posix()
        if name not in files:
            raw = path.read_bytes()
            target = snapshot / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            files[name] = sha256(raw).hexdigest()
        return files[name]

    for path in sorted((output / "Batches").rglob("*")):
        if path.is_file() and path.suffix.lower() in NATIVE:
            copy(path)
    for path in sorted((output / "Plans").glob("*.json")):
        copy(path)
    for path in sorted((output / "Captures").glob("*/*.json")):
        if path.resolve(strict=True) != path.absolute():
            raise ValueError(f"redirected capture receipt: {path}")
        receipt = Read(path)
        for archive in receipt.get("archives", []):
            source = Path(archive["path"])
            if copy(source) != archive["sha256"]:
                raise ValueError(f"native archive changed: {source}")
            archive["path"] = str(snapshot / source.relative_to(output))
        Publish(snapshot / path.relative_to(output), receipt)
    if not any(Path(name).suffix.lower() in NATIVE for name in files):
        raise ValueError("registry has no native files")
    Publish(snapshot / "Files.json", {p: pin for p, pin in files.items() if Path(p).suffix.lower() in NATIVE})


def Replay(owner, reader, snapshot, result):
    run = subprocess.run([sys.executable, "-IB", __file__, "replay", owner, reader, snapshot, result],
                         cwd=reader, capture_output=True, text=True, timeout=3600)
    if run.returncode:
        raise ValueError("reader replay failed:\n" + run.stdout + run.stderr)
    return Load(result)


def Load(path):
    return json.loads(path.read_bytes())


def Stages(qualification, snapshot):
    from CaptureTools.Catalogue.Recipes.FixedChamferRegistry import KChamferStudyPairs
    results = {}
    scope = {"output": snapshot}
    for path in sorted((snapshot / "Plans").glob("*.json")):
        plan = Load(path)
        recipe = path.stem
        if recipe in KChamferStudyPairs:
            continue
        roles = tuple(plan.get("cases", {}))
        if "error" in plan or not roles or not all(
            (snapshot / "Captures" / recipe / (role + ".json")).is_file() for role in roles
        ):
            results[recipe] = {"status": "unavailable"}
            continue
        try:
            captured = dict(reports={}, bytes={})
            qualification.ReadResultInputs(scope, recipe, roles, captured)
            result = qualification.EvaluateResult(scope, recipe, plan, captured)
        except Exception as error:
            result = {"status": "crashed", "reason": f"{type(error).__name__}: {error}"}
        result.pop("traceback", None)
        for field in result.get("fields", {}).values():
            field.pop("traceback", None)
        results[recipe] = result
    return results


def Parameters(raw, suffix, open_document):
    try:
        document = open_document(raw, source_format="solidworks" + suffix, strict=True,
                                 include_brep=False, include_tessellation=False)
    except (ValueError, KeyError, OSError, TypeError, IndexError, AttributeError) as error:
        return {"error": [type(error).__name__, str(error)]}
    owners = {step.id: step.name for step in document.feature_timeline}
    owners.update({sketch.id: sketch.name for sketch in document.sketches})
    values = {}
    for p in document.parameters:
        key = json.dumps([p.name, p.role.value], ensure_ascii=False)
        row = dict(id=p.id, owner=p.owner_id, owner_name=owners.get(p.owner_id),
                   value=p.value.value, unit=p.value.unit, kind=p.value.kind.value,
                   expression=None if p.expression is None else [
                       p.expression.source, p.expression.parameter_ids, p.expression.language])
        values.setdefault(key, []).append(row)
    return {key: sorted(rows, key=lambda row: json.dumps(row, sort_keys=True)) for key, rows in values.items()}


def Run(owner, reader, snapshot, result):
    owner, reader = owner.resolve(strict=True), reader.resolve(strict=True)
    sys.path[:0] = [str(reader / "src"), str(owner / "re/automation")]
    from convert import open_document
    import convert.adapters.solidworks as adapter
    from InferenceGrid.Authoring.Independent import RegistryQualification as qualification

    if not Path(adapter.__file__).resolve().is_relative_to(reader / "src"):
        raise ValueError("unexpected SOLIDWORKS reader")
    files = Load(snapshot / "Files.json")
    cache, parameters = {}, {}
    for path, digest in files.items():
        raw = (snapshot / path).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"snapshot native file changed: {path}")
        suffix = Path(path).suffix.lower()
        key = suffix, digest
        if key not in cache:
            cache[key] = Parameters(raw, suffix, open_document)
        parameters[path] = cache[key]
    result.write_text(json.dumps(dict(stages=Stages(qualification, snapshot), files=files,
                                      parameters=parameters), allow_nan=False, sort_keys=True),
                      encoding="utf-8")


def Changes(before, after):
    if before["files"] != after["files"] or before["parameters"].keys() != after["parameters"].keys():
        raise ValueError("reader replay changed the native file roster")
    changes = {}
    for path, old in before["parameters"].items():
        new = after["parameters"][path]
        if "error" in new and old != new:
            raise ValueError(f"candidate reader failed on {path}: {new['error']}")
        for key in old.keys() | new.keys():
            if old.get(key) != new.get(key):
                change = dict(path=path, parameter=key, before=old.get(key), after=new.get(key))
                identity = sha256(json.dumps(change, sort_keys=True).encode()).hexdigest()
                changes[identity] = change
    return changes


def Compare(before, after, targets, explanations):
    old, new = before["stages"], after["stages"]
    if old.keys() != new.keys() or not targets.keys() <= old.keys():
        raise ValueError("reader replay changed the recipe roster or lacks a ticket recipe")
    rank = {"unavailable": 0, "crashed": 1, "held": 2, "partial": 3, "read": 4, "qualified": 4}
    improved = []
    for recipe, previous in old.items():
        current = new[recipe]
        a, b = rank[previous["status"]], rank[current["status"]]
        passed = {key for key, row in previous.get("fields", {}).items() if rank[row["status"]] == 4}
        now = {key for key, row in current.get("fields", {}).items() if rank[row["status"]] == 4}
        if b < a or passed - now:
            raise ValueError(f"reader regression in {recipe}: {previous} -> {current}")
        if now - passed or b == 4 and b > a:
            improved.append(recipe)
    if targets.keys() - set(improved):
        raise ValueError("reader did not improve every ticket recipe")
    changes = Changes(before, after)
    if not isinstance(explanations, dict) or changes.keys() != explanations.keys() or any(
        not isinstance(reason, str) or not reason.strip() for reason in explanations.values()
    ):
        raise ValueError("parameter differences require one explanation per change")
    return dict(improved=improved, before=old, after=new, native_files=before["files"],
                parameter_changes={key: {**row, "explanation": explanations[key]} for key, row in changes.items()})


if __name__ == "__main__":
    action, *argv = sys.argv[1:]
    if action == "replay":
        Run(*map(Path, argv))
    elif action == "diff":
        baseline, candidate, target = map(Path, argv)
        target.write_text(json.dumps(Changes(Load(baseline), Load(candidate)), indent=2, sort_keys=True),
                          encoding="utf-8")
    else:
        raise ValueError(f"unknown reader verification action: {action}")
