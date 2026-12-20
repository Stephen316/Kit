# SPDX-License-Identifier: MIT
"""Correlate measured distance-chamfer offsets with native indices; no rule is promoted."""
import hashlib
import json
import math
from pathlib import Path

from CaptureTools.Catalogue.Recipes.FixedChamferRegistry import KChamferStudyPairs
from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

BASELINE = "chamfer-distance-distance"
RECIPES = (BASELINE, *KChamferStudyPairs)
RECEIPT_ERRORS = (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError, ArithmeticError, StopIteration)
TOLERANCE_MM = 1e-5


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-8, abs_tol=TOLERANCE_MM)


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("non-finite or non-numeric observation")
    return float(value)


def offsets(vertices):
    if not isinstance(vertices, list):
        raise ValueError("missing measured vertices")
    points = []
    for value in vertices:
        if not isinstance(value, list) or len(value) != 3:
            raise ValueError("invalid vertex")
        points.append(tuple(number(v) for v in value))
    out = []
    for axis in (0, 1):
        other = 1-axis
        maximum = (40., 20.)
        candidates = [p for p in points if close(p[other],maximum[other]) and
                      0 < p[axis] < maximum[axis] and not close(p[axis],maximum[axis])]
        if len(candidates) != 2 or not all(any(close(p[2], z) for p in candidates) for z in (0.,10.)):
            raise ValueError("vertex offsets are not uniquely witnessed at both edge endpoints")
        values = [maximum[axis]-p[axis] for p in candidates]
        if not close(*values):
            raise ValueError("edge endpoint offsets disagree")
        out.append(sum(values)/2)
    return out


def observation(reading):
    chamfer=reading["chamfer"]
    if chamfer.get("kind") != "chamfer" or chamfer.get("type") != 2 or type(chamfer.get("flipped")) is not bool:
        raise ValueError("unexpected native chamfer or flip state")
    if reading.get("body_count") != 1 or reading.get("surface_body_count") != 0:
        raise ValueError("unexpected captured body roster")
    native=[number(chamfer["distance1_m"])*1000,number(chamfer["distance2_m"])*1000]
    if min(native) <= 0:
        raise ValueError("non-positive native distance")
    return {"native_index_mm":native, "offset_xy_mm":offsets(reading["result_body"]["vertices_mm"]),
            "flipped":chamfer["flipped"]}


def extract(recipe, report):
    case = ValidateSolid(dict(recipe=recipe, parameters={}))
    if report["case"] != case or report["measurements"]["configured_case"] != case:
        raise ValueError("study configuration mismatch")
    obs = report["measurements"]["observations"]
    if "document_reopen" in obs and "fresh_reopen" not in obs:
        obs = {**obs, "fresh_reopen": obs["document_reopen"]}
    CheckSolidReads(case, obs)
    baseline = observation(obs["baseline"])
    reopened = obs["reopened_files"]
    expected = {f"{recipe}-solidworks-baseline-{suffix}.SLDPRT" for suffix in ("a", "b")}
    archives = report["archives"]
    if len(archives) != len(expected) or {a["file"] for a in archives} != expected or set(reopened) != expected:
        raise ValueError("reopened baseline roster differs from capture archives")
    for reading in (obs["fresh_reopen"]["measurements"], obs["unchanged_rebuild"], *reopened.values()):
        item = observation(reading)
        if item["flipped"] != baseline["flipped"] or any(
            not close(a, b)
            for a, b in zip(item["native_index_mm"] + item["offset_xy_mm"],
                            baseline["native_index_mm"] + baseline["offset_xy_mm"], strict=True)
        ):
            raise ValueError("reopened reading differs from baseline")
    return dict(recipe=recipe, requested_insert_mm=KChamferStudyPairs.get(recipe, [3, 2]), **baseline,
                archives=[{"file": a["file"], "sha256": a["sha256"]} for a in archives])


def Correlate(reports):
    """Consume capture receipts keyed by recipe; return candidates, never a qualified mapping."""
    if not isinstance(reports, dict) or set(reports)-set(RECIPES):
        raise ValueError("unexpected capture roster")
    return Compare([extract(name, reports[name]) for name in RECIPES if name in reports])


def Compare(rows):
    missing = [name for name in RECIPES if name not in {row["recipe"] for row in rows}]
    result={"status":"incomplete" if missing else "unresolved", "qualified":False,
            "missing":missing, "observations":rows, "candidates":[]}
    if missing:
        return result
    if len({r["flipped"] for r in rows}) != 1:
        result["reason"]="native flip state differs across cases"
        return result
    baseline = rows[0]
    changes = []
    for row in rows[1:]:
        def changed(field):
            return [i for i, (after, before) in enumerate(zip(row[field], baseline[field], strict=True))
                    if not close(after, before)]

        requested = changed("requested_insert_mm")
        native = changed("native_index_mm")
        axes = changed("offset_xy_mm")
        if len(requested) != 1 or len(native) != 1 or len(axes) != 1:
            result["reason"] = "intervention does not independently vary one insertion argument, native index and geometric axis"
            return result
        arg, index, axis = requested[0], native[0], axes[0]
        if not all(close(row[field][i], row["requested_insert_mm"][arg])
                   and close(baseline[field][i], baseline["requested_insert_mm"][arg])
                   for field, i in (("native_index_mm", index), ("offset_xy_mm", axis))):
            result["reason"] = "measured changes disagree with the requested intervention"
            return result
        changes.append(dict(recipe=row["recipe"], insertion_argument=arg, native_index=index, axis="xy"[axis]))
    result["interventions"] = changes
    if len({c["native_index"] for c in changes}) != 2 or len({c["axis"] for c in changes}) != 2:
        result["reason"] = "interventions do not independently vary both native indices and geometric axes"
        return result
    for mapping in ((0,1),(1,0)):
        if all(all(close(row["native_index_mm"][i],row["offset_xy_mm"][mapping[i]]) for i in (0,1)) for row in rows):
            result["candidates"].append({"native_index_0_axis":"xy"[mapping[0]],"native_index_1_axis":"xy"[mapping[1]]})
    result["status"]="candidate" if len(result["candidates"])==1 else "ambiguous" if result["candidates"] else "unresolved"
    result["reason"]="correlation only; independent held-out evidence and loader tracing remain required"
    return result


def load_receipt(output, recipe, pins):
    path = output / "Captures" / recipe / "structure.json"
    if path.resolve(strict=True) != path:
        raise ValueError("redirected chamfer receipt")
    raw = path.read_bytes()
    pins[recipe] = hashlib.sha256(raw).hexdigest()
    report = json.loads(raw)
    if "native_rejection" in report:
        return report
    for archive in report["archives"]:
        source = Path(archive["path"])
        file = source.resolve(strict=True)
        if (file != source or not file.is_relative_to(output / "Batches") or file.name != archive["file"]
                or hashlib.sha256(file.read_bytes()).hexdigest() != archive["sha256"]):
            raise ValueError("study archive mismatch")
    return report


def CaptureResult(output, recipe):
    pins = {}
    try:
        report = load_receipt(output.resolve(strict=True), recipe, pins)
        if "native_rejection" in report:
            return dict(status="rejected", stage="capture", reason=str(report["native_rejection"])[:300])
        extract(recipe, report)
    except RECEIPT_ERRORS as exc:
        return dict(status="held", stage="receipt", reason=str(exc)[:300])
    return dict(status="captured", stage="study", reason="verified capture-only chamfer evidence",
                receipt_sha256=pins[recipe])


def Study(output):
    rows = []
    pins = {}
    issues = {}
    output = output.resolve(strict=True)
    for recipe in RECIPES:
        path = output / "Captures" / recipe / "structure.json"
        if not path.exists():
            continue
        try:
            report = load_receipt(output, recipe, pins)
            if "native_rejection" in report:
                raise ValueError(str(report["native_rejection"]))
            rows.append(extract(recipe, report))
        except RECEIPT_ERRORS as exc:
            issues[recipe] = str(exc)[:300]
    result = Compare(rows)
    if issues:
        result.update(status="held", issues=issues)
    return dict(result, receipt_pins=pins)
