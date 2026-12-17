# SPDX-License-Identifier: MIT
"""Compare exposed retained blind bosses with owner-local dimensions."""
import math
from CaseEvidence import CaseEvidence
from ExtrusionDimensions import Dimensions
from PlanChallenges import Require


def Compare(row, findings, build, exposed):
    from convert import open_document
    case = CaseEvidence(row)
    samples = case["samples"]
    Require(set(case["tokens"]).issubset(exposed), "unexposed comparison control")
    Require(not {s["source"] for s in samples}.intersection(f["source"] for f in findings), "working source overlaps controls")
    observations = []
    for sample in samples:
        Require(sample["build"] == build, "different control build")
        native = [f for f in sample["native"]["feature_tree"] if f["type"] == "Extrusion" and f.get("operation")]
        Require(len(native) == 1, "ambiguous native extrusion")
        native = native[0]
        op = native["operation"]
        if op.get("end_condition") != 0 or op.get("both_directions") is not False or op.get("reverse_direction") is not False:
            continue
        Require(not any(native[k] for k in ("suppressed", "error_code", "warning")), "invalid native extrusion")
        doc = open_document(sample["raw"], source_format="solidworks.sldprt", strict=True, include_brep=False, include_tessellation=False)
        owners = [s for s in doc.feature_timeline if s.name == native["name"] and s.attributes.get("native_type") == "Extrusion"]
        Require(len(owners) == 1, "ambiguous decoded owner")
        owner = owners[0]
        signature = {k: owner.attributes.get(k) for k in ("native_type", "family_code", "schema_code", "operation_code", "termination_code")}
        Require(all(v is not None for v in signature.values()), "incomplete extrusion identity")
        dimensions = Dimensions(sample["raw"], owner)
        Require(len(dimensions) == 1, "owner is not single dimension")
        scalar, = dimensions.values()
        depth = op.get("depth_m")
        Require(type(depth) in (int, float) and math.isfinite(depth) and depth > 0 and math.isclose(scalar["value"], depth, rel_tol=1e-11, abs_tol=1e-13), "native depth mismatch")
        observations.append(dict(source=sample["source"], checkpoint=sample["checkpoint"], signature=signature, dimensions=dimensions, operation=op))
    Require(len({o["operation"]["depth_m"] for o in observations}) >= 2, "control lacks depth variation")
    return dict(tokens=case["tokens"], observations=observations, status="comparison_only")


def Discover(groups, findings, build, exposed):
    matches, held, used = [], [], set()
    for group in groups.values():
        for row in group:
            recipe = row[2]["case"]["recipe"]
            try:
                comparison = Compare(row, findings, build, exposed)
                Require(used.isdisjoint(comparison["tokens"]), "overlapping control evidence")
                used.update(comparison["tokens"])
                matches.append(dict(recipe=recipe, **comparison))
            except (ValueError, KeyError, TypeError, OSError, ImportError, RuntimeError) as error:
                held.append(dict(recipe=recipe, reason=str(error)[:180]))
    return dict(matches=matches, held=held, status="comparison_only", publication=False)


