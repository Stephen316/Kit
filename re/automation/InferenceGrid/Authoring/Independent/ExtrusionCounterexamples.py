# SPDX-License-Identifier: MIT
"""Select informative retained SOLIDWORKS extrusion discovery cases."""
import math
import sqlite3
from hashlib import sha256

from CaseEvidence import ControlTokens
from CompareExtrusions import Compare
from ExtrusionDimensions import Shape
from ReplayRetained import SourceKey
from Records import digest


def TrainingTokens(db):
    return frozenset(token for (token,) in db.execute(
        "SELECT token FROM exposure GROUP BY token HAVING min(owner)='training' AND max(owner)='training'"))


def TokenDigest(tokens):
    pin = sha256()
    for token in sorted(tokens):
        pin.update(bytes.fromhex(digest(token)))
    return pin.hexdigest()


def Finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def FitChoices(rows, names, fields):
    choices = {}
    for field in sorted(fields):
        expected = [r["operation"].get(field) for r in rows]
        if all(map(Finite, expected)):
            matching = [
                name for name in names
                if all(r["dimensions"][name]["value"] == value
                       for r, value in zip(rows, expected, strict=True))
            ]
            choices[field] = dict(names=matching, values=sorted(set(expected)))
    return choices


def TargetFields(rows, names, failed):
    choices = FitChoices(rows, names, {k for k in rows[0]["operation"] if k.endswith("_m")})
    return {
        field: choice for field, choice in choices.items()
        if field in failed or (choice["names"] and any(choice["values"])
                               and (len(choice["names"]) > 1 or len(choice["values"]) < 2))
    }


def Effect(choices, rows, names):
    predicted = FitChoices(rows, names, choices)
    remaining = {}
    eliminated = varying = 0
    for field, before in choices.items():
        outcome = predicted.get(field, before)
        names_left = sorted(set(before["names"]).intersection(outcome["names"]))
        values = sorted(set(before["values"]).union(outcome["values"]))
        remaining[field] = dict(names=names_left, values=values)
        eliminated += len(before["names"]) - len(names_left)
        varying += bool(names_left and len(before["values"]) < 2 <= len(values))
    return eliminated, varying, remaining


def SelectCounterexamples(groups, comparisons, models, build, training_tokens, *,
                          excluded_tokens=(), previous=None):
    """Refine candidate evidence using only training-owned retained native saves."""
    training_tokens = frozenset(training_tokens)
    excluded_tokens = frozenset(excluded_tokens)
    training = {}
    recipes = {}
    initial_tokens = set()
    for recipe, entry in sorted(comparisons.items()):
        check = entry.get("comparison", {})
        tokens = set(check.get("tokens", []))
        observations = check.get("observations", [])
        if tokens and tokens <= training_tokens and observations and initial_tokens.isdisjoint(tokens):
            training[recipe] = list(observations)
            initial_tokens.update(tokens)
        else:
            training[recipe] = []
            recipes[recipe] = dict(status="held", reason="missing disjoint training-owned comparison")

    failed = {m["recipe"]: sorted(m["fields"]) for m in models if m.get("counterexamples")}
    findings = [finding for entry in comparisons.values() for finding in entry["findings"]]
    working = {"archive:" + finding["source"] for finding in findings}
    blocked = initial_tokens | excluded_tokens | working
    targets = {}
    for recipe, rows in training.items():
        if not rows:
            continue
        shape = Shape(rows[0]["signature"], rows[0]["dimensions"])
        if any(Shape(r["signature"], r["dimensions"]) != shape for r in rows):
            recipes[recipe] = dict(status="held", reason="training saves have different extrusion owners")
            continue
        choices = TargetFields(rows, shape[-1], failed.get(recipe, []))
        if choices:
            targets[recipe] = dict(shape=shape, choices=choices,
                                   schemas=sorted({r["signature"]["schema_code"] for r in rows}))
    eligible = training_tokens - blocked
    sources = {}
    for group in groups.values():
        for row in group:
            recipe = row[2]["case"]["recipe"]
            pin = digest(list(SourceKey(row)))
            if recipe in targets and "source:" + pin in eligible:
                sources[pin] = row
    fingerprint = digest(dict(version=1, build=build, targets=targets, training=training,
                              eligible=TokenDigest(eligible), blocked=TokenDigest(blocked),
                              sources=sorted(sources)))
    report = dict(input=fingerprint, progress=0, training=training, recipes=recipes,
                  examined_tokens=[], capture_authorized=False)
    if previous and previous.get("status") in ("no_progress", "unchanged_no_progress") and previous.get("input") == fingerprint:
        report["status"] = "unchanged_no_progress"
        for recipe, target in targets.items():
            recipes[recipe] = dict(status="held", reason="unchanged retained evidence",
                                   fields=target["choices"], selected=[])
        report["examined_tokens"] = sorted(set(previous.get("examined_tokens", ())) & training_tokens)
        return report

    controls = {recipe: [] for recipe in targets}
    examined = set()
    retryable = False
    rejected = {recipe: {} for recipe in targets}
    for pin, row in sorted(sources.items()):
        case = row[2]["case"]
        recipe = case["recipe"]
        target = targets[recipe]
        try:
            case_tokens = ControlTokens(case)
            if not case_tokens <= training_tokens or not blocked.isdisjoint(case_tokens):
                raise ValueError("case has unowned or overlapping exposure")
            check = Compare(row, findings, build, training_tokens)
            tokens = set(check["tokens"])
            if not tokens <= training_tokens or not blocked.isdisjoint(tokens):
                raise ValueError("native saves have unowned or overlapping exposure")
            examined.update(tokens)
            rows = check["observations"]
            if not rows or any(Shape(r["signature"], r["dimensions"]) != target["shape"]
                               or r["signature"]["schema_code"] not in target["schemas"] for r in rows):
                raise ValueError("different extrusion owner scope")
            controls[recipe].append((pin, check))
        except (OSError, ImportError, RuntimeError, sqlite3.Error) as exc:
            retryable = True
            rejected[recipe][pin] = str(exc)[:180]
        except (ValueError, KeyError, TypeError) as exc:
            rejected[recipe][pin] = str(exc)[:180]

    for recipe, target in targets.items():
        choices = target["choices"]
        trace = []
        while True:
            ranked = []
            for pin, check in controls[recipe]:
                if not blocked.isdisjoint(check["tokens"]):
                    continue
                eliminated, varying, remaining = Effect(choices, check["observations"], target["shape"][-1])
                if eliminated or varying:
                    ranked.append((-eliminated, -varying, pin, check, remaining))
            if not ranked:
                break
            eliminated, varying, pin, chosen, remaining = min(ranked, key=lambda row: row[:3])
            blocked.update(chosen["tokens"])
            training[recipe].extend(chosen["observations"])
            trace.append(dict(source=pin, tokens=chosen["tokens"], eliminated=-eliminated,
                              newly_varying=-varying, before=choices, after=remaining))
            choices = remaining
        report["progress"] += len(trace)
        recipes[recipe] = dict(status="refined" if trace else "held",
                               reason=("retained counterexample selected" if trace else
                                       "no additional eligible control distinguishes the candidates"),
                               fields=choices, selected=trace, rejected=rejected[recipe])
    report.update(examined_tokens=sorted(examined), retryable=retryable)
    report["status"] = "refined" if report["progress"] else ("retryable" if retryable else "no_progress")
    return report
