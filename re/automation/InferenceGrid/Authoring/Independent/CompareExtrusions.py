# SPDX-License-Identifier: MIT
"""Compare working extrusion signatures to already exposed native control edits."""
from CaseEvidence import CaseEvidence
from PlanChallenges import Require


def Compare(row, findings, build, exposed):
    from convert import open_document
    from ExtrusionDimensions import Dimensions
    case = CaseEvidence(row)
    Require(set(case["tokens"]) <= exposed, "control includes reserved or unrecorded evidence")
    samples = case["samples"]
    Require(all("archive:"+s["source"] in exposed for s in samples), "unexposed comparison control")
    Require(not {s["source"] for s in samples}.intersection(f["source"] for f in findings),
            "working source overlaps comparison controls")
    observations = []
    for sample in samples:
        Require(sample["build"] == build, "different extrusion control build")
        native, = [f for f in sample["native"]["feature_tree"] if f["name"] == "RecipeFeature"]
        doc = open_document(sample["raw"], source_format="solidworks.sldprt", strict=True,
                            include_brep=False, include_tessellation=False)
        owner, = [s for s in doc.feature_timeline if s.name == native["name"]
                  and s.attributes.get("native_type") == "Extrusion"]
        signature = {k: owner.attributes.get(k) for k in (
            "native_type", "family_code", "schema_code", "operation_code", "termination_code")}
        Require(all(v is not None for v in signature.values()), "incomplete extrusion identity")
        Require(native["operation"]["kind"]=="extrude" and not any(native[k] for k in ("suppressed","error_code","warning")), "invalid native extrusion")
        observations.append(dict(source=sample["source"], checkpoint=sample["checkpoint"],
                                 signature=signature, dimensions=Dimensions(sample["raw"],owner), operation=native["operation"]))
    return dict(tokens=case["tokens"],observations=observations, matches=[
        dict(source=f["source"], feature=f["feature"],
             matching_saves=sum(o["signature"] == f["feature"] for o in observations))
        for f in findings], status="comparison_only")
