# SPDX-License-Identifier: MIT
"""Exercise RankGaps.py as a real process on copies of a finished working run."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys


def Command(run, output, *extra):
    script = Path(__file__).with_name("RankGaps.py")
    return subprocess.run([sys.executable, "-B", str(script), "--run", str(run), "--output", str(output), "--exposure-unchecked",
                           *map(str, extra)], capture_output=True, text=True, timeout=900)


def Load(path):
    return json.loads(path.read_bytes())


def Save(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def Require(condition, reason):
    if not condition:
        raise ValueError(reason)


def Clone(run, target):
    shutil.copytree(run / "Output", target / "Output")
    return target / "Output" / "Documents.json"


def Refused(result, output, text):
    Require(result.returncode == 1 and text in result.stderr and not output.exists(),
            "expected refusal: " + text + " got " + str(result.returncode) + " " + result.stderr[-300:])


def Main():
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--run", type=Path, required=True, help="finished run holding at least two parts")
    parser.add_argument("--output", type=Path, required=True, help="unused directory for the evidence")
    args = parser.parse_args()
    root = args.output
    root.mkdir(parents=True)
    passed = []

    first = Command(args.run, root / "First")
    Require(first.returncode in (0, 3), first.stderr)
    second = Command(args.run, root / "Second")
    names = sorted(p.name for p in (root / "First").iterdir())
    Require(second.returncode == first.returncode and names == sorted(p.name for p in (root / "Second").iterdir())
            and all((root / "First" / n).read_bytes() == (root / "Second" / n).read_bytes() for n in names),
            "a fresh process produced different output")
    passed.append("repeat run is byte identical")

    ranking, selection = Load(root / "First/Ranking.json"), Load(root / "First/Selection.json")
    Require(ranking["parts"] and ranking["ranked"], "nothing was ranked")
    Require(selection["capture_authorized"] is False and all(d["capture_authorized"] is False
            for d in selection["decisions"]), "ranking claimed capture authority")
    roles = {}
    for name, batch in selection["batches"].items():
        roles.setdefault(name.split("-")[1], set()).update(t for c in batch.values() for t in c["tokens"])
        Require(Load(root / "First" / (name + "Plan.json"))["samples"].keys() == batch.keys(), "planner roster differs")
    if roles:
        Require(roles["probe"] and roles["holdout"] and not roles["probe"] & roles["holdout"], "holdout overlaps probe")
        passed.append("planner accepted disjoint probe and holdout cases")
        third = Command(args.run, root / "Third", "--reserved", root / "First/Selection.json")
        Require(third.returncode in (0, 3), third.stderr)
        later = {t for b in Load(root / "Third/Selection.json")["batches"].values() for c in b.values()
                 for t in c["tokens"]}
        Require(not later & (roles["probe"] | roles["holdout"]), "a reserved case was selected twice")
        passed.append("reserved cases are never selected again")

    Refused(Command(args.run, root / "Missing" / "Out", "--reserved", root / "absent.json"), root / "Missing/Out", "absent")
    occupied = Command(args.run, root / "First")
    Require(occupied.returncode == 2, "an existing result was overwritten")
    passed.append("existing output is preserved")

    index = Clone(args.run, root / "Running")
    Save(index, dict(Load(index), state="running"))
    Refused(Command(root / "Running", root / "RunningOut"), root / "RunningOut", "has not finished")
    passed.append("interrupted run is refused")

    index = Clone(args.run, root / "Damaged")
    report = Load(index)
    entry = next(e for p, e in sorted(report["documents"].items()) if p.lower().endswith(".sldprt"))
    target = root / "Damaged/Output" / entry["directory"] / "document.json"
    target.write_bytes(target.read_bytes()[:-2])
    result = Command(root / "Damaged", root / "DamagedOut")
    Require(result.returncode in (0, 3), result.stderr)
    damaged = Load(root / "DamagedOut/Ranking.json")
    Require(entry["sha256"] in damaged["unavailable"] and entry["sha256"] not in damaged["parts"]
            and len(damaged["parts"]) == len(ranking["parts"]) - 1, "damage was not isolated to one part")
    Refused(Command(root / "Damaged", root / "DamagedCompare", "--baseline", root / "First/Ranking.json"),
            root / "DamagedCompare", "same nonempty source roster")
    passed.append("damaged part is isolated and cannot earn repair credit")

    index = Clone(args.run, root / "Lost")
    report = Load(index)
    for entry in report["documents"].values():
        target = root / "Lost/Output" / entry["directory"] / "document.json"
        document = Load(target)
        steps = document["feature_timeline"]["$tuple"]
        kept = [s for s in steps if s["kind"]["value"] != "extrusion"]
        if len(kept) < len(steps):
            break
    else:
        raise ValueError("the run needs one part with an extrusion")
    document["feature_timeline"]["$tuple"] = kept
    Save(target, document)
    entry["document"] = sha256(target.read_bytes()).hexdigest()
    Save(index, report)
    result = Command(root / "Lost", root / "LostOut", "--baseline", root / "First/Ranking.json")
    Require(result.returncode in (0, 3), result.stderr)
    comparison = Load(root / "LostOut/Comparison.json")["parts"][entry["sha256"]]
    Require(comparison["refused"] == "features disappeared" and not comparison["closed"], "a lost feature earned credit")
    passed.append("dropping a feature earns no repair credit")

    index = Clone(args.run, root / "Unread")
    report = Load(index)
    for entry in report["documents"].values():
        target = root / "Unread/Output" / entry["directory"] / "document.json"
        document = Load(target)
        if document["sketches"]["$tuple"]:
            break
    else:
        raise ValueError("the run needs one part with a sketch")
    document["sketches"]["$tuple"] = []
    Save(target, document)
    entry["document"] = sha256(target.read_bytes()).hexdigest()
    Save(index, report)
    result = Command(root / "Unread", root / "UnreadOut", "--baseline", root / "First/Ranking.json")
    Require(result.returncode in (0, 3), result.stderr)
    comparison = Load(root / "UnreadOut/Comparison.json")["parts"][entry["sha256"]]
    Require(comparison["refused"] and not comparison["closed"], "lost sketches earned credit")
    passed.append("dropping sketches earns no repair credit")

    changed_rules = dict(ranking, rule_sha256="0" * 64)
    Save(root / "DifferentRules.json", changed_rules)
    Refused(Command(args.run, root / "DifferentRulesOut", "--baseline", root / "DifferentRules.json"),
            root / "DifferentRulesOut", "different grouping rules")
    passed.append("different grouping rules cannot earn repair credit")

    index = Clone(args.run, root / "ExactField")
    report = Load(index)
    fallback = None
    for entry in report["documents"].values():
        target = root / "ExactField/Output" / entry["directory"] / "document.json"
        document = Load(target)
        steps = document["feature_timeline"]["$tuple"]
        candidates = [s for s in steps if (s.get("definition") or {}).get("$type") == "ExtrusionFeature"
                      and not s.get("suppressed")]
        if candidates and fallback is None:
            fallback = (entry, target, document, candidates[0])
        step = next((s for s in candidates if s["definition"].get("direction") is not None), None)
        if step:
            break
    else:
        Require(fallback is not None, "the run needs an unsuppressed extrusion")
        entry, target, document, step = fallback
    had_direction = step["definition"].get("direction") is not None
    step["definition"]["direction"] = None
    Save(target, document)
    entry["document"] = sha256(target.read_bytes()).hexdigest()
    Save(index, report)
    missing = Command(root / "ExactField", root / "ExactFieldOut")
    Require(missing.returncode in (0, 3), missing.stderr)
    field_ranking = Load(root / "ExactFieldOut/Ranking.json")
    matches = [g for g in field_ranking["ranked"] if g["stage"] == "missing_extrusion_direction"
               and entry["sha256"] in g["sources"] and step["id"] in g["sources"][entry["sha256"]]["features"]]
    Require(len(matches) == 1 and matches[0].get("field") == "direction", "exact direction field not attributed")
    generic = [g for g in field_ranking["ranked"] if g["stage"] == "unverified_semantics"
               and g["reason"] == "direction_frame_operation_require_independent_evidence"]
    Require(generic and all("field" not in g for g in generic), "generic evidence was attributed to a field")
    restored_run = args.run
    if not had_direction:
        restored_run = root / "DirectionFixture"
        restored_index = Clone(args.run, restored_run)
        restored_report = Load(restored_index)
        restored_entry = next(e for e in restored_report["documents"].values() if e["sha256"] == entry["sha256"])
        restored_target = restored_run / "Output" / restored_entry["directory"] / "document.json"
        restored_document = Load(restored_target)
        restored_step = next(s for s in restored_document["feature_timeline"]["$tuple"] if s["id"] == step["id"])
        restored_step["definition"]["direction"] = {"$type": "Vector3", "x": 0, "y": 0, "z": 1}
        Save(restored_target, restored_document)
        restored_entry["document"] = sha256(restored_target.read_bytes()).hexdigest()
        Save(restored_index, restored_report)
    comparison = Command(restored_run, root / "ExactFieldRestored", "--baseline", root / "ExactFieldOut/Ranking.json")
    Require(comparison.returncode in (0, 3), comparison.stderr)
    compared = Load(root / "ExactFieldRestored/Comparison.json")
    part = compared["parts"][entry["sha256"]]
    Require(matches[0]["gap"] in part["closed"] and not part["refused"]
            and compared["gaps"][matches[0]["gap"]].get("field") == "direction",
            "restored exact field was not compared as a field")
    Require(not any(g["gap"] in part["closed"] for g in generic), "generic evidence gap closed")
    shutil.rmtree(root / "ExactField")
    if not had_direction:
        shutil.rmtree(restored_run)
    passed.append("only the exact direction field is attributed and closed; generic evidence remains")

    for label, field in (("FirstEnum", "end_condition"), ("SecondEnum", "second_end_condition")):
        index = Clone(args.run, root / label)
        report = Load(index)
        same = next(e for e in report["documents"].values() if e["sha256"] == entry["sha256"])
        target = root / label / "Output" / same["directory"] / "document.json"
        document = Load(target)
        owner = next(s for s in document["feature_timeline"]["$tuple"] if s["id"] == step["id"])
        Require(field in owner["definition"], "the extrusion lacks an end-condition slot")
        owner["definition"][field] = {"$enum": "ExtrusionEndCondition", "value": "native:999999"}
        Save(target, document)
        same["document"] = sha256(target.read_bytes()).hexdigest()
        Save(index, report)
        extra = ("--baseline", root / "FirstEnumOut/Ranking.json") if label == "SecondEnum" else ()
        result = Command(root / label, root / (label + "Out"), *extra)
        Require(result.returncode in (0, 3), result.stderr)
    first_enum = Load(root / "FirstEnumOut/Ranking.json")
    second_enum = Load(root / "SecondEnumOut/Ranking.json")
    def field_gap(ranking, field):
        found = [g for g in ranking["ranked"] if g["stage"] == "uninterpreted_code" and g.get("field") == field
                 and entry["sha256"] in g["sources"] and step["id"] in g["sources"][entry["sha256"]]["features"]]
        Require(len(found) == 1, "uninterpreted enum field not uniquely identified: " + field)
        return found[0]["gap"]
    first_gap = field_gap(first_enum, "end_condition")
    second_gap = field_gap(second_enum, "second_end_condition")
    compared = Load(root / "SecondEnumOut/Comparison.json")["parts"][entry["sha256"]]
    Require(first_gap != second_gap and first_gap in compared["closed"] and second_gap in compared["added"]
            and first_gap not in compared["moved"], "different fields were conflated")
    shutil.rmtree(root / "FirstEnum")
    shutil.rmtree(root / "SecondEnum")
    passed.append("neighbouring enum fields have distinct identities and comparison results")

    for mode in ("wrong", "duplicate", "duplicate-native"):
        index = Clone(args.run, root / ("Identity-" + mode))
        report = Load(index)
        for entry in report["documents"].values():
            target = root / ("Identity-" + mode) / "Output" / entry["directory"] / "document.json"
            document = Load(target)
            part = ranking["parts"][entry["sha256"]]
            represented = [v for v in part.get("representations", {}).values() if v["outcome"] == "partial"]
            sketch = next((v for v in represented if v["target_path"].startswith("/sketches/")), None)
            support = (document["sketches"]["$tuple"][int(sketch["target_path"].rsplit("/", 1)[1])]
                       ["support_plane_id"] if sketch else None)
            plane = next((v for v in represented if v["target_path"].startswith("/support_planes/")
                          and document["support_planes"]["$tuple"][int(v["target_path"].rsplit("/", 1)[1])]["id"] != support), None)
            if sketch and plane:
                break
        else:
            raise ValueError("the run needs a represented sketch and plane in one part")
        def get(path):
            value = document
            for component in path.strip("/").split("/"):
                value = value[int(component)] if isinstance(value, list) else value[component]
            return value
        if mode == "wrong":
            get(sketch["feature_path"])["sketch_id"] = "sldprt:sketch:999999999"
            get(plane["target_path"])["id"] = "sldprt:plane:999999999"
        else:
            sketch_copy = dict(get(sketch["target_path"]))
            plane_copy = dict(get(plane["target_path"]))
            if mode == "duplicate-native":
                sketch_copy["id"] += ":duplicate"
                plane_copy["id"] += ":duplicate"
            document["sketches"]["$tuple"].append(sketch_copy)
            document["support_planes"]["$tuple"].append(plane_copy)
        Save(target, document)
        entry["document"] = sha256(target.read_bytes()).hexdigest()
        Save(index, report)
        result = Command(root / ("Identity-" + mode), root / ("IdentityOut-" + mode),
                         "--baseline", root / "First/Ranking.json")
        Require(result.returncode in (0, 3), result.stderr)
        mutated = Load(root / ("IdentityOut-" + mode) / "Ranking.json")["parts"][entry["sha256"]]
        for old in (sketch, plane):
            current = next(v for v in mutated["representations"].values() if v["feature_path"] == old["feature_path"])
            Require(current["outcome"] == "undecoded" and current["target_path"] is None,
                    mode + " identity was counted as represented")
        comparison = Load(root / ("IdentityOut-" + mode) / "Comparison.json")["parts"][entry["sha256"]]
        Require(comparison["refused"] and not comparison["closed"], "identity loss earned repair credit")
        shutil.rmtree(root / ("Identity-" + mode))
        passed.append(mode + " sketch and plane identity is not represented or credited")

    reserved = {pin for pin, part in ranking["parts"].items() if part["split"] in ("holdout", "quarantine")}
    Require(not any(reserved & set(d["usable_sources"]) for d in selection["decisions"]), "reserved part offered for use")
    Require(not any(d["decision"] in ("repair_tool", "investigate_reader", "identify_class", "design_decision")
                    and not d["usable_sources"] for d in selection["decisions"]),
            "an action depends only on reserved parts")
    passed.append("reserved parts are never offered as working evidence")

    for name in ("Running", "Damaged", "Lost", "Unread"):
        shutil.rmtree(root / name)
    Save(root / "Checks.json", dict(status="passed", checks=passed, parts=len(ranking["parts"])))
    print("\n".join(passed))


if __name__ == "__main__":
    Main()
