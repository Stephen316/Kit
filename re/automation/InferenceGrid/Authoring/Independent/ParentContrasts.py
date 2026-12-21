"""Find missed parent switches in retained, already exposed structural controls."""
import argparse
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import sys


def differences(a, b, path=()):
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
        for key in sorted(a):
            yield from differences(a[key], b[key], path + (key,))
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (left, right) in enumerate(zip(a, b)):
            yield from differences(left, right, path + (i,))
    elif type(a) is not type(b) or a != b:
        yield path, a, b


def contrasts(cases):
    for left, right in combinations(sorted(cases), 2):
        a, b = cases[left], cases[right]
        delta = list(differences(a["inputs"], b["inputs"]))
        if len(delta) != 1 or a["context"] != b["context"]:
            continue
        path, before, after = delta[0]
        if not all(isinstance(value, str) and value for value in (before, after)):
            continue
        names = a["native"].keys()
        if names != b["native"].keys() or not {before, after} <= names:
            continue
        changed = {}
        for owner in sorted(names):
            old, new = set(a["native"][owner]), set(b["native"][owner])
            if old - new != {before} or new - old != {after}:
                continue
            changed[owner] = old & new
        for owner, common in changed.items():
            first, second = a["decoded"].get(owner), b["decoded"].get(owner)
            if first is None or second is None:
                outcome = "unresolved_owner"
            elif set(first) - set(second) == {before} and set(second) - set(first) == {after}:
                outcome = "switch_observed"
            else:
                outcome = "missed_switch"
            errors = []
            for name, case, actual in ((left, a, first), (right, b, second)):
                expected = set(case["native"][owner])
                if actual is None or expected != set(actual):
                    errors.append(dict(case=name, unresolved=actual is None,
                                       missing=sorted(expected - set(actual or [])),
                                       extra=sorted(set(actual or []) - expected)))
            yield dict(parent_differences=errors, cases=[left, right], input_path=path, values=[before, after], owner=owner,
                       also_changed_parents=sorted(common & changed.keys()),
                       measured=[a['native'][owner], b['native'][owner]], decoded=[first, second], outcome=outcome)


def unique(rows):
    result = {}
    for name, parents in rows:
        if not name or name in result or len(set(parents)) != len(parents):
            raise ValueError(f"ambiguous feature or parent list: {name}")
        result[name] = sorted(parents)
    return result


def read_case(folder, pin, exposed):
    from RegistryQualification import Load, Require, Digest
    from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads
    from convert import open_document

    report = Load(folder / "structure.json", pin)
    case, receipt, measured = report["case"], report["receipt"], report["measurements"]
    name = folder.name
    Require(report["application"] == "solidworks" and report["verification_mode"] == "fresh_process"
            and name == case["recipe"] == receipt["recipe_id"] == measured["recipe_id"]
            and not receipt["errors"] and not measured["errors"]
            and Digest(case) == Digest(measured["configured_case"])
            and report["configuration_sha256"] == measured["configuration_sha256"] == receipt["configuration_sha256"],
            f"{name}: inconsistent capture")
    reopened = measured["observations"]["reopened_files"]
    files = {f"{name}-solidworks-baseline-{suffix}.SLDPRT" for suffix in ("a", "b")}
    Require(set(reopened) == files, f"{name}: expected two baseline saves")
    Require(set(CheckSolidReads(case, measured["observations"])) == files, "verified archive roster differs")
    inputs = dict(case)
    del inputs["recipe"]
    inputs["options"] = dict(case["options"], program=dict(case["options"]["program"]))
    program = inputs["options"]["program"]
    Require(program.pop("recipe_sha256") == measured["written_recipe_sha256"], "recipe pin differs")
    saves = {}
    for rows in (receipt["native_files"], report["archives"]):
        Require(len(rows) == len(files) and {r["file"] for r in rows} == files, "archive roster differs")
        for row in rows:
            key = row["file"]
            identity = (row["sha256"], row["size_bytes"])
            Require(saves.setdefault(key, identity) == identity and not row["save_errors"], "save differs")
    observations = []
    for key in sorted(files):
        path = folder / key
        Require(path.resolve(strict=True) == path.absolute(), "redirected archive")
        digest, size = saves[key]
        Require(digest in exposed, "unexposed archive is ineligible for training")
        raw = path.read_bytes()
        Require(len(raw) == size and sha256(raw).hexdigest() == digest, "archive digest differs")
        tree = reopened[key]["feature_tree"]
        native = unique((f["name"], f["parents"]) for f in tree if not f["suppressed"])
        doc = open_document(raw, source_format="solidworks.sldprt", strict=True,
                            include_brep=False, include_tessellation=False)
        timeline = doc.FeatureTimeline
        names = {f.EntityId: f.EntityName for f in timeline}
        Require(len(names) == len(timeline), "duplicate timeline identity")
        decoded = unique((f.EntityName, [names[i] for i in f.InputFeatureIds]) for f in timeline)
        observations.append((native, decoded))
    Require(observations[0] == observations[1], f"{name}: repeat saves disagree")
    return dict(inputs=inputs, context=[report["capture_tools"], measured["exact_application_build"]],
                recipe_sha256=measured["written_recipe_sha256"],
                native=native, decoded=decoded, saves=saves, report_sha256=pin)


def registered_plan(proposal, compiled):
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    from RegistryQualification import Digest, Plan, Recipes, Require

    name = proposal["id"]
    builders = dict(Recipes({name}, scope_structure=True))
    if name not in builders:
        return {}
    builder = builders[name]
    Require(Digest(builder.get("insert")) == Digest(proposal), f"{name}: registered setup differs")
    plan = Plan(name, builder)
    Require(plan.get("kind") == "structure", f"{name}: expected a structural plan")
    case = ValidateSolid(plan["cases"]["structure"])
    Require(Digest(case["options"]["program"]) == Digest(dict(compiled, edits=[], variants=[])),
            f"{name}: registry program differs")
    return dict(status="registered_training", registry_plan=plan)


def challenges(cases, switches):
    from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import INSERT_BUILDERS, descriptor, insert_program
    from RegistryQualification import Digest, Require

    measured = {}
    for recipe, case in sorted(cases.items()):
        measured.setdefault(Digest([case["context"], case["inputs"]]), []).append(recipe)
    plans = {}
    skipped = []
    seen = set()
    for switch in switches:
        contrast = {key: switch[key] for key in ("cases", "owner", "input_path")}
        for name in switch["cases"]:
            source = dict(contrast, source_recipe=name)
            key = Digest(source)
            if key in seen:
                skipped.append(dict(source, reason="duplicate_contrast"))
                continue
            seen.add(key)
            if switch["also_changed_parents"]:
                skipped.append(dict(source, reason="shared_parent_also_changed"))
                continue
            if switch["outcome"] != "missed_switch":
                skipped.append(dict(source, reason=switch["outcome"]))
                continue
            if name not in INSERT_BUILDERS:
                skipped.append(dict(source, reason="unsupported_recipe"))
                continue
            builder = INSERT_BUILDERS[name]
            inputs = cases[name]["inputs"]
            program = inputs["options"]["program"]
            original = insert_program(inputs, builder)
            Require(cases[name]["recipe_sha256"] == original.pop("recipe_sha256")
                    and all(Digest(program[k]) == Digest(v) for k, v in original.items()),
                    f"{name}: current recipe differs from measured program")
            setup = list(original["operation"].get("setup", []))
            indices = [i for i, step in enumerate(setup) if step["name"] in switch["values"]]
            if len(indices) != 2 or {setup[i]["name"] for i in indices} != set(switch["values"]):
                skipped.append(dict(source, reason="setup_targets_not_unique"))
                continue
            i, j = indices
            if list(differences(setup[i], setup[j])) != [(("name",), setup[i]["name"], setup[j]["name"])]:
                skipped.append(dict(source, reason="setup_targets_differ_beyond_name"))
                continue
            setup[i], setup[j] = setup[j], setup[i]
            proposal = dict(builder["insert"], id=f"{name}-reverse-order-{key[:16]}", setup=setup)
            compiled = insert_program(inputs, descriptor(proposal))
            reversed_program = dict(program, operation=compiled["operation"])
            reversed_inputs = dict(inputs, options=dict(inputs["options"], program=reversed_program))
            prior = measured.get(Digest([cases[name]["context"], reversed_inputs]))
            if prior:
                skipped.append(dict(source, reason="setup_already_measured", recipes=prior))
                continue
            Require(proposal["id"] not in plans, "challenge recipe identity collision")
            plans[proposal["id"]] = dict(source, recipe=proposal, program=compiled,
                                         expected_parents=cases[name]["native"][switch["owner"]],
                                         status="proposed_only")
            plans[proposal["id"]].update(registered_plan(proposal, compiled))
    return plans, skipped


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from RegistryQualification import Clean, Load, Require, WriteNew, ROOT
    sys.path.append(str(ROOT / "re/automation"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("reader", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = Load(args.manifest)
    root = args.reader.resolve(strict=True)
    revision = manifest["reader_revision"]
    Clean(root, revision)
    sys.path.insert(0, str(root / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root / "src"), "unexpected reader")
    catalogue = Load(Path(manifest["catalogue"]), manifest["catalogue_sha256"])
    exposed = set(catalogue["exposed_sources"])
    cases = {}
    seen = set()
    for name, pin in sorted(manifest["reports"].items()):
        Require(name and name not in (".", "..") and Path(name).name == name, "invalid case path")
        case = read_case(args.manifest.parent / name, pin, exposed)
        for digest, _ in case["saves"].values():
            Require(digest not in seen, "repeated archive digest")
            seen.add(digest)
        cases[name] = case
    switches = list(contrasts(cases))
    proposals, skipped = challenges(cases, switches)
    Clean(root, revision)
    WriteNew(args.output, dict(scope="training_only", publication=False, reader_revision=revision,
                               catalogue_sha256=manifest["catalogue_sha256"], cases=cases, switches=switches,
                               challenges=proposals, skipped_challenges=skipped))


if __name__ == "__main__":
    main()
