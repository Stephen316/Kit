# SPDX-License-Identifier: MIT
"""Turn ranked gaps into executable experiments or a precise refusal. Never authorizes capture."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
AUTOMATION = HERE.parents[2]
for entry in (str(HERE), str(HERE.parent), str(AUTOMATION), str(AUTOMATION.parents[1] / "src")):
    if entry not in sys.path:
        sys.path.append(entry)
from InferenceGrid.Authoring.ReadCases import KRecipeModes, MakeCase
from InferenceGrid.FeatureSpecs import ReadSpecs
from RefillCandidates import RefillCandidates
from Records import digest

# A route needs a typed class or operation code. Several entries mean the owner alone cannot choose one.
CLASSES = {
    "moCirPattern_c": ("pattern-circular",), "moLPattern_c": ("pattern-linear",),
    "moSweepCut_c": ("sweep-cut",), "moSweep_c": ("sweep-boss", "sweep-thin"),
    "moHelix_c": ("curve-helix", "curve-spiral"), "moRefAxis_c": ("ref-axis",),
    "moDraft_c": ("draft-neutral",), "moMirrorSolid_c": ("mirror-body",), "moSketchHole": ("hole-simple",),
    "moMirrorPattern_c": ("pattern-mirror",), "mo3DProfileFeature_c": ("sketch-3d",), "moShell_c": ("shell",),
    "moBlendCut_c": ("loft-cut",), "moBlend_c": ("loft-boss", "loft-centerline", "loft-thin"),
    "moDeleteBody_c": ("delete-body",),
    "Chamfer_c": ("chamfer-angle-distance", "chamfer-distance-distance", "chamfer-face-face", "chamfer-offset-face",
                  "chamfer-vertex"),
    "moRefPlane_c": ("plane-angle", "plane-coincident", "plane-mid", "plane-offset", "plane-parallel",
                     "plane-perpendicular", "plane-projected", "plane-tangent"),
}
# The reader types only equal-distance chamfers, which neither recipe states exactly.
DEFINITIONS = {"FilletFeature": ("fillet-constant",),
               "ChamferFeature": ("chamfer-angle-distance", "chamfer-distance-distance"),
               "ShellFeature": ("shell",), "HoleFeature": ("hole-simple",)}
REVOLVES = ("P05", "revolve-midplane", "revolve-thin", "revolve-two-direction")
# Codes hold only for the boss and cut families that a focused reader or paired control already covers.
EXTRUSIONS = {(320, 0, 0): ("P03",), (320, 0, 4): ("extrude-up-to",), (320, 0, 6): ("extrude-midplane",),
              (458, 2, 0): ("P04",)}
ORIENTATION = {"basis-yz", "basis-xz", "direction-negative"}
RETAINED_ORIENTATION = {"plane-yz", "plane-xz", "direction-negative", "reverse"}
STAGES = {"undecoded_feature", "unverified_semantics", "uninterpreted_code"}


def Recipes(owner):
    if not owner:
        return ()
    if owner["native_class"] in CLASSES:
        return CLASSES[owner["native_class"]]
    if owner["definition"] in DEFINITIONS:
        return DEFINITIONS[owner["definition"]]
    if owner["definition"] == "ThinExtrude":
        return ("extrude-thin",)
    if owner["kind"] == "extrusion":
        code = owner["family_code"], owner["operation_code"], owner["termination_code"]
        if owner["start_condition"] == "offset" and code[:2] == (320, 0):
            return ("extrude-offset-start",)
        return EXTRUSIONS.get(code, ())
    if owner["kind"] == "revolution":
        return ("revolve-cut",) if owner["native_type"] == "Cut-Revolve" else REVOLVES
    return ()


def Baseline(recipe, catalogue):
    """Find the reviewed feature and capture mode that can build this recipe."""
    specs = ReadSpecs()
    for feature in sorted(catalogue["features"]):
        identity = specs["app_index"].get(("solidworks", feature))
        if identity is None or recipe not in (identity, specs["recipes"][identity].get("pair_recipe")):
            continue
        for mode in KRecipeModes:
            sample = MakeCase("solidworks", feature, {}, mode)
            if sample is not None and sample["case"]["recipe"] == recipe:
                return feature, mode, sample
    return None


def RetainedControls(recipe):
    """Accept a retained set only while every archive still matches its capture receipt."""
    for receipt in sorted((AUTOMATION / "PairedCaptures" / recipe).glob("solidworks-*/receipt.json")):
        record = json.loads(receipt.read_bytes())
        prefix = recipe + "-solidworks-"
        measured = (receipt.parent / record["measurements"]).read_bytes()
        if sha256(measured).hexdigest() != record["measurement_receipt_sha256"]:
            raise ValueError("retained measurements differ from their receipt: " + recipe)
        observed = json.loads(measured)["observations"]["reopened_files"]
        roles = {}
        for item in record["native_files"]:
            path = receipt.parent / item["file"]
            seen = observed.get(item["file"]) or {}
            if (seen.get("open_status") != {"errors": 0, "warnings": 0} or not seen.get("body_count")
                    or not seen.get("volume_mm3") or not seen.get("feature_tree")
                    or any(f.get("error_code") != 0 or f.get("warning") not in (False, 0)
                           for f in seen["feature_tree"])):
                raise ValueError("retained control lacks a healthy measurement: " + item["file"])
            if (record["errors"] or item["save_errors"] or item["save_warnings"] or not path.is_file()
                    or sha256(path.read_bytes()).hexdigest() != item["sha256"]):
                raise ValueError("retained control differs from its receipt: " + item["file"])
            roles[item["file"].removeprefix(prefix).rsplit(".", 1)[0]] = item["sha256"]
        if ({"baseline-a", "baseline-b", "units-inch"} <= roles.keys()
                and any(r.startswith("edit-") for r in roles) and len(set(roles.values())) == len(roles)):
            return dict(folder=str(receipt.parent.relative_to(AUTOMATION.parents[1])), roles=roles)
    return None


def Experiment(recipe, catalogue, reserved):
    found = Baseline(recipe, catalogue)
    if found is None:
        return dict(status="missing_primitive", reason="no reviewed builder can author this recipe")
    feature, mode, sample = found
    if mode == "holdout":
        return dict(status="reserved_holdout", reason="this family is reserved and cannot train a rule")
    retained = RetainedControls(recipe)
    if retained:
        return dict(status="retained_controls", reason="matched controls already exist and need no capture",
                    retained=retained, contrasts=sorted(retained["roles"]))
    program = sample["case"]["options"].get("program", {})
    contrasts = sorted([e["parameter"] for e in program.get("edits", [])]
                       + [v["name"] for v in program.get("variants", [])])
    bindings = program.get("bindings", {})
    owned = sorted(e["parameter"] for e in program.get("edits", [])
                   if bindings.get(e["parameter"], {}).get("owner") == "RecipeFeature")
    missing = [name for name, present in (("one driving edit", program.get("edits")),
                                          ("unit change", "units-inch" in contrasts)) if not present]
    if missing:
        return dict(status="incomplete_controls", missing=missing, contrasts=contrasts,
                    reason="the recipe cannot separate the field from noise without " + " and ".join(missing))
    entry = dict(feature=feature, selection=sample)
    chosen, used = [], set(reserved)
    for candidate in RefillCandidates(entry, mode, digest([recipe, catalogue["catalogue_sha256"]])):
        if used.isdisjoint(candidate["tokens"]):
            used.update(candidate["tokens"])
            chosen.append(candidate)
        if len(chosen) == 2:
            break
    if len(chosen) != 2:
        return dict(status="exhausted", contrasts=contrasts,
                    reason="no unused probe and independent holdout remain in the bounded pool")
    states = [2 + len(c["selection"]["case"]["options"]["program"]["variants"]) + len(c["edits"]) for c in chosen]
    return dict(status="executable", reason="owner admission and exposure checks remain required", mode=mode, owned=owned,
                feature=feature, contrasts=contrasts, cases=dict(zip(("probe", "holdout"), chosen)),
                cost=dict(native_cases=2, planned_saves=sum(states)),
                observe=["bytes stay equal in both repeat saves and in the inch save",
                         "the same typed owner changes under each single edit",
                         "the rule from the probe predicts every holdout value before it is opened"],
                falsifiers=["the candidate changes between repeat saves", "two edits move the same candidate",
                            "an unrelated edit moves the candidate", "one holdout value differs"],
                stop="submit the probe once and re-evaluate before any other case")


def Decide(gap, experiments, catalogue, reserved):
    base = dict(gap=gap["gap"], stage=gap["stage"], reason=gap["reason"], owner=gap["owner"], files=gap["files"],
                designs=gap["designs"], blocked=gap["blocked"], sources=sorted(gap["sources"]),
                usable_sources=gap["usable_sources"], capture_authorized=False)
    if gap["category"] == "tool_fault":
        if not gap["usable_sources"]:
            return dict(base, decision="reserved_evidence",
                        next="only reserved parts show this fault, reproduce it on an independent control")
        return dict(base, decision="repair_tool", next="reproduce the fault on one usable source and fix the reader")
    if gap["category"] == "infrastructure":
        return dict(base, decision="retry_infrastructure", next="restore the host or input and read the source again")
    if gap["category"] == "housekeeping":
        return dict(base, decision="deferred", next="no design intent is carried by this folder record")
    reserved_only = dict(base, decision="reserved_evidence",
                         next="only reserved parts show this, obtain an independent part before mapping it")
    if gap["stage"] not in STAGES:
        if not gap["usable_sources"]:
            return reserved_only
        return dict(base, decision="investigate_reader",
                    next="trace the reader or vendor loader at this stop on a usable source")
    recipes = Recipes(gap["owner"])
    if not recipes:
        owner = gap["owner"]
        if not gap["usable_sources"] and (not owner["native_class"] or "ProfileFeature_c" in owner["native_class"]):
            return reserved_only
        if owner["definition"] == "NativeFeatureDefinition" and not owner["native_class"]:
            return dict(base, decision="identify_class",
                        next="recover the record class for this " + str(owner["native_type"]) + " before choosing a recipe")
        if owner["native_class"] in ("moProfileFeature_c", "moOriginProfileFeature_c"):
            return dict(base, decision="investigate_reader",
                        next="map this sketch record, its shape is authored by many recipes")
        known = owner["native_class"] or owner["native_type"]
        if owner["kind"] == "extrusion":
            known = "{} {}/{}/{}".format(known, owner["family_code"], owner["operation_code"], owner["termination_code"])
        return dict(base, decision="missing_primitive", next="identify or build a recipe for " + str(known))
    if len(recipes) > 1:
        states = {r: experiments.setdefault(r, Experiment(r, catalogue, reserved))["status"] for r in recipes}
        if set(states.values()) == {"reserved_holdout"}:
            return dict(base, decision="reserved_holdout", recipes=list(recipes),
                        next="add a discovery recipe for this family, its existing recipes stay held out")
        if not gap["usable_sources"]:
            return dict(reserved_only, recipes=list(recipes))
        return dict(base, decision="design_decision", recipes=list(recipes), states=states,
                    next="find the typed field that selects one recipe, do not guess from the name")
    recipe, = recipes
    experiment = experiments.setdefault(recipe, Experiment(recipe, catalogue, reserved))
    result = dict(base, recipe=recipe, next=experiment["reason"])
    if experiment["status"] not in ("executable", "retained_controls"):
        return dict(result, decision=experiment["status"])
    contrasts = set(experiment["contrasts"])
    # An edit to a seed or profile moves the feature without touching its own record.
    if gap["stage"] == "undecoded_feature" and not (experiment["status"] == "retained_controls" or experiment.get("owned")):
        return dict(result, decision="irrelevant_contrast",
                    next="every edit belongs to another feature, so this record would not be isolated")
    if gap["stage"] == "unverified_semantics" and not contrasts & (ORIENTATION | RETAINED_ORIENTATION):
        return dict(result, decision="irrelevant_contrast",
                    next="the recipe never changes direction or support, so it cannot test this fact")
    if gap["stage"] == "uninterpreted_code":
        return dict(result, decision="irrelevant_contrast",
                    next="changing dimensions cannot name an unread code, vary the option that writes it")
    return dict(result, decision=experiment["status"])


def Select(ranking, catalogue, reserved=(), exposure_hold=None):
    """Decide every gap. Gaps that share a recipe share one experiment."""
    if ranking.get("schema_version") != 1 or ranking["capture_authorized"] is not False:
        raise ValueError("unsupported ranking")
    experiments = {}
    decisions = [Decide(gap, experiments, catalogue, frozenset(reserved)) for gap in ranking["ranked"]]
    if exposure_hold is not None:
        for decision in decisions:
            if decision["decision"] == "executable":
                decision.update(decision="exposure_held", next=exposure_hold, exposure_reason=exposure_hold)
        for experiment in experiments.values():
            if experiment["status"] == "executable":
                experiment.update(status="exposure_held", reason=exposure_hold)
    wanted = {d["recipe"] for d in decisions if d["decision"] == "executable"}
    batches = {}
    for recipe in sorted(wanted):
        experiment = experiments[recipe]
        for role, case in experiment["cases"].items():
            batches.setdefault(experiment["mode"] + "-" + role, {})[case["identity"]] = case
    tokens = [t for batch in batches.values() for case in batch.values() for t in case["tokens"]]
    if len(tokens) != len(set(tokens)):
        raise ValueError("selected experiments share a case")
    ready = next((d for d in decisions if d["decision"] in ("retained_controls", "executable", "repair_tool")), None)
    return dict(schema_version=1, decisions=decisions, next=ready, batches=batches,
                experiments={r: {k: v for k, v in e.items() if k != "cases"} for r, e in sorted(experiments.items())},
                capture_authorized=False, native_acceptance="not_established")
