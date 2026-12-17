# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from AdvanceChallenges import MajorArcs
from CycleContext import Load
from ProgressCapture import CaseKey, Guard, PreviouslyPlanned, SUPPORTED, ValidateRequest, Worktree
from Records import digest


REFERENCE_CONTROLS = {
    "mirror-body": {
        "discriminator": "selected mirror plane identity versus fixed Right Plane or an inferred axis",
        "target_a": {"name": "Right Plane", "normal": [1, 0, 0], "offset_mm": 0},
        "target_b": {"name": "MirrorOffsetPlane", "normal": [1, 0, 0], "offset_mm": -11.375},
        "hold_fixed": ["seed body", "seed dimensions", "merge", "knit", "selection mark"],
        "negative_controls": ["reopen after renaming selected plane without changing its identity",
                              "move the unselected plane while retaining the selected reference",
                              "deny a prediction linking the unchanged original Right Plane"],
        "requirements": ["select independently constructed plane by identity",
                         "verify selected plane and reflection translation in a separate reopen"],
    },
    "extrude-up-to": {
        "discriminator": "selected end-plane identity versus fixed EndPlane or a depth-only interpretation",
        "target_a": {"name": "EndPlane", "normal": [0, 0, 1], "offset_mm": 30},
        "target_b": {"name": "AlternateEndPlane", "normal": [0, 0, 1], "offset_mm": 43.125},
        "hold_fixed": ["start face", "profile", "direction", "seed body", "up-to end condition"],
        "negative_controls": ["reopen after renaming selected plane without changing its identity",
                              "move the unselected plane without changing termination",
                              "deny a prediction linking the now-unselected EndPlane"],
        "requirements": ["construct two eligible end planes in the same model",
                         "switch only the selected end reference",
                         "verify selected native reference and resulting body in a separate reopen"],
    },
}


def Evidence(rows):
    cases = [row[2]["case"] for row in rows]
    dimensions = sorted({key for case in cases for key in case["parameters"]})
    counts = {key: len({case["parameters"][key] for case in cases if key in case["parameters"]})
              for key in dimensions}
    operation_edits = set()
    for case in cases:
        program = case.get("options", {}).get("program", {})
        for edit in program.get("edits", ()):
            key = edit["parameter"]
            binding = program.get("bindings", {}).get(key, {})
            field = binding.get("field", "")
            if field.startswith("operation."):
                operation_edits.add(field)
    return dict(cases=len(cases), sources=digest([row[1] for row in rows]),
                baseline_cardinality=counts, operation_edits=sorted(operation_edits))


def Normalize(ctx, case):
    root = Path(ctx.config["capture_root"]).resolve(strict=True)
    Worktree(root, ctx.config["capture_revision"])
    code = (
        "import json,sys;"
        "sys.path[:0]=sys.argv[1:];"
        "from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid;"
        "print(json.dumps(ValidateSolid(json.load(sys.stdin)),allow_nan=False))"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(root / "re/automation"), str(root / "src")],
        input=json.dumps(case, allow_nan=False), capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def Admission(ctx, request, state):
    case, feature = ValidateRequest(request)
    normalized = Normalize(ctx, case)
    key = CaseKey(normalized)
    folder = ctx.guard / "ProgressCapture"
    identity = sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()
    if (folder / (identity + ".json")).exists():
        return "attempted", "existing claim for the normalized case"
    for prior in Path(ctx.fields["output"]).glob("Crossed*/Admission.json"):
        if CaseKey(Normalize(ctx, Load(prior)["case"])) == key:
            return "attempted", "existing crossed control for the normalized case"
    history = {ctx.output / "Challenges"}
    handover = ctx.guard / "DefaultResearch.json"
    if handover.exists():
        supervisor = Load(handover)
        if supervisor["snapshot"] == ctx.snapshot:
            for worker in supervisor["workers"].values():
                if worker["script"] == "AdvanceChallenges.py" and worker["snapshot"] == ctx.snapshot:
                    history.add(Path(worker["receipts"]))
    for root in sorted(history):
        result = root / digest(case) / "Outcome.json"
        if result.exists():
            return "attempted", "existing outcome for the proposed case"
    try:
        PreviouslyPlanned(state, normalized)
        Guard(ctx.path, ctx.snapshot, feature, case["recipe"])
    except (ValueError, OSError) as exc:
        return "held", str(exc)
    return "native_ready", "unattempted discriminator accepted by the current guard"


def MajorArcControls(ctx, state):
    if "prior_challenges" not in ctx.config:
        return []
    ctx.sdk()
    plans = []
    for request in MajorArcs(ctx):
        recipe = request["case"]["recipe"]
        status, reason = Admission(ctx, request, state)
        result = dict(recipe=recipe, status=status, discriminator=request["discriminator"],
                      evidence=dict(parent=request["parent"], examined=request["examined"]),
                      requirements=[] if status == "attempted" else [reason])
        if status == "native_ready":
            result.update(request, rule=digest(ctx.rule(recipe)))
        plans.append(result)
    return plans


def SwitchControls(ctx):
    path = ctx.config.get("inputs", {}).get("switches")
    if not path or not Path(path).exists():
        return []
    progress = Load(Path(path))
    pins = progress.get("pins", {})
    if (progress.get("status") != "drained" or pins.get("reader") != ctx.config["pins"]["reader"]
            or progress.get("epoch") != digest(dict(pins=pins, epoch=ctx.epoch))):
        return []
    plans = []
    for recipe, gaps in sorted(progress.get("held", {}).items()):
        if not isinstance(gaps, dict):
            continue
        for key, gap in sorted(gaps.items()):
            if not isinstance(gap, dict) or gap.get("reason") not in ("ambiguous", "refuted", "unresolved"):
                continue
            field = gap.get("field", key.split("@", 1)[0])
            requirements = ["replay retained discovery cases while reserving three independent cases",
                            "reject candidates contradicted by independently reopened operation values"]
            status = "retained_counterexample_ready"
            if gap.get("reason") in ("unresolved", "refuted"):
                status = "needs_loader_evidence"
                requirements = ["recover a new candidate from loader evidence before scheduling capture"]
            elif gap.get("discovery_exhausted"):
                status = "missing_native_capability"
                requirements = ["extend the reviewed native owner with an explicit operation toggle",
                                "capture both switch states with independently changed nuisance parameters",
                                "reserve three disjoint cases for verification before publishing a projection"]
            if field == "tangent_propagation":
                requirements.append("use a seed with adjacent tangent edges and verify the selected edge chain")
            if field == "offset_reverse":
                requirements.append("cross offset reversal with direction reversal and sketch frame orientation independently")
            plans.append(dict(recipe=recipe, field=key, status=status,
                              discriminator="separate competing owned operation-switch predictions",
                              evidence=dict(switch_epoch=progress["epoch"], gap=gap),
                              requirements=requirements, native_acceptance="not_established"))
    return plans


def Plan(ctx):
    ctx.check()
    state = json.loads(ctx.raw)
    policy = state.get("refill_evidence", {})
    held = policy.get("holds", {})
    excluded = set(policy.get("excluded", ()))
    held_features = {name for names in state.get("retained_feature_holds", {}).values() for name in names}
    field_report = Path(ctx.fields["output"]) / "Progress.json"
    fields = Load(field_report) if field_report.exists() else {}
    field_holds = fields.get("held", {}) if fields.get("epoch") == ctx.epoch else {}
    active = fields.get("rules", {}) if fields.get("epoch") == ctx.epoch else {}

    plans = []
    for recipe in sorted(set(ctx.recipes) | set(held) | excluded):
        proof = Evidence(ctx.recipes.get(recipe, ()))
        feature = SUPPORTED[recipe][0] if recipe in SUPPORTED else None
        entry = dict(recipe=recipe, evidence=proof)
        if recipe in REFERENCE_CONTROLS:
            control = REFERENCE_CONTROLS[recipe]
            entry.update(status="missing_native_capability", **control)
        elif recipe in held or recipe in excluded or feature in held_features:
            entry.update(status="held", discriminator="resolve retained capture hold",
                         requirements=["review the recorded hold using distinct verification evidence",
                                       "obtain admission from the native owner"])
            if recipe in held:
                entry["evidence"]["hold"] = held[recipe]
            if recipe in field_holds:
                entry["evidence"]["field_hold"] = field_holds[recipe]
        elif recipe in field_holds:
            entry.update(status="needs_measurement", discriminator="reconcile retained evidence with the withdrawn or missing decoder",
                         requirements=["identify the owned field and an independently measured edit",
                                       "verify a candidate against unseen archives and a negative control"])
            entry["evidence"]["field_hold"] = field_holds[recipe]
        else:
            entry.update(status="observed" if recipe in active else "retained_evidence_available",
                         discriminator="establish an unresolved difference before scheduling native capture",
                         requirements=["name an untested alternative explanation and its independent measurement"])
        plans.append(entry)
    plans.extend(MajorArcControls(ctx, state))
    plans.extend(SwitchControls(ctx))
    ctx.check()
    return plans
