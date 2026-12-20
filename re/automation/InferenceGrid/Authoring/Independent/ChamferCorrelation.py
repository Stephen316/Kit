# SPDX-License-Identifier: MIT
"""Correlate measured distance-chamfer offsets with native indices; no rule is promoted."""
import hashlib
import json
import math
from pathlib import Path

RECIPES = ("chamfer-distance-distance", "chamfer-distance-study-first", "chamfer-distance-study-second")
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
    if report.get("case",{}).get("recipe") != recipe:
        raise ValueError("capture recipe differs from input key")
    measurements=report["measurements"]
    if measurements["configured_case"]["recipe"] != recipe:
        raise ValueError("measurement recipe differs from input key")
    operation=measurements["configured_case"]["options"]["program"]["operation"]
    if recipe != RECIPES[0] and operation.get("capture_only") is not True:
        raise ValueError("study capture-only marker missing")
    obs=measurements["observations"]
    baseline=observation(obs["baseline"])
    reopened=obs["reopened_files"]
    expected={a["file"] for a in report["archives"] if "-baseline-" in a["file"]}
    if len(expected)!=2 or set(reopened)!=expected:
        raise ValueError("reopened baseline roster differs from capture archives")
    for name in sorted(expected):
        item=observation(reopened[name])
        if item["flipped"] != baseline["flipped"] or any(not close(a,b) for a,b in zip(item["native_index_mm"]+item["offset_xy_mm"],baseline["native_index_mm"]+baseline["offset_xy_mm"])):
            raise ValueError("reopened reading differs from baseline")
    return {"recipe":recipe, **baseline, "archives":[{"file":a["file"],"sha256":a["sha256"]} for a in report["archives"] if a["file"] in expected]}


def Correlate(reports):
    """Consume capture receipts keyed by recipe; return candidates, never a qualified mapping."""
    if not isinstance(reports, dict) or set(reports)-set(RECIPES):
        raise ValueError("unexpected capture roster")
    rows=[extract(name,reports[name]) for name in RECIPES if name in reports]
    missing=[name for name in RECIPES if name not in reports]
    result={"status":"incomplete" if missing else "unresolved", "qualified":False,
            "missing":missing, "observations":rows, "candidates":[]}
    if missing:
        return result
    if len({r["flipped"] for r in rows}) != 1:
        result["reason"]="native flip state differs across cases"
        return result
    base=rows[0]["native_index_mm"]
    changes=[]
    for row in rows[1:]:
        changed=[i for i in (0,1) if not close(row["native_index_mm"][i],base[i])]
        changes.append(changed)
    if sorted(changes)!=[[0],[1]]:
        result["reason"]="actual native readings do not independently vary each index"
        return result
    for mapping in ((0,1),(1,0)):
        if all(all(close(row["native_index_mm"][i],row["offset_xy_mm"][mapping[i]]) for i in (0,1)) for row in rows):
            result["candidates"].append({"native_index_0_axis":"xy"[mapping[0]],"native_index_1_axis":"xy"[mapping[1]]})
    result["status"]="candidate" if len(result["candidates"])==1 else "ambiguous" if result["candidates"] else "unresolved"
    result["reason"]="correlation only; independent held-out evidence and loader tracing remain required"
    return result


def Study(output):
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    reports = {}
    pins = {}
    try:
        for recipe in RECIPES:
            path = output / "Captures" / recipe / "structure.json"
            if not path.exists():
                continue
            raw = path.read_bytes()
            report = json.loads(raw)
            pins[recipe] = hashlib.sha256(raw).hexdigest()
            if "native_rejection" in report:
                raise ValueError(str(report["native_rejection"])[:300])
            expected = ValidateSolid(dict(recipe=recipe, parameters={}))
            if report["case"] != expected or report["measurements"]["configured_case"] != expected:
                raise ValueError("study configuration mismatch")
            for archive in report["archives"]:
                file = Path(archive["path"]).resolve(strict=True)
                if (not file.is_relative_to(output / "Batches") or file.name != archive["file"]
                        or hashlib.sha256(file.read_bytes()).hexdigest() != archive["sha256"]):
                    raise ValueError("study archive mismatch")
            reports[recipe] = report
        result = Correlate(reports)
    except (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError, ArithmeticError) as exc:
        result = dict(status="held", qualified=False, reason=str(exc)[:300])
    return dict(result, receipt_pins=pins)
