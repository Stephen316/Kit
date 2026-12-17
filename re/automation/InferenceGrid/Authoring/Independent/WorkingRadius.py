# SPDX-License-Identifier: MIT
"""Fit a radius candidate without the working archive or any sibling edits."""
from CaseEvidence import CaseEvidence, CompareNative
from OperationFields import Decode, Fit, Inputs, Require
from Records import digest


def RadiusTrial(groups, findings, build, published=None):
    targets = {finding["source"] for finding in findings}
    cases = [CaseEvidence(row) for group in groups.values() for row in group
             if row[2]["case"]["recipe"] == "fillet-constant"]
    excluded, reserved, controls = set(), [], []
    for case in cases:
        if any(s["source"] in targets for s in case["samples"]):
            excluded.update(case["tokens"])
            reserved.append(case)
    for case in cases:
        if excluded.isdisjoint(case["tokens"]) and all(s["build"] == build for s in case["samples"]):
            controls.append(case)
            excluded.update(case["tokens"])
    Require(len(controls) >= 4, "insufficient disjoint radius controls")
    if published is not None:
        candidate = published["candidate"]
        plan, mirrors = candidate["plan"],candidate["mirror_deltas"]
        Require(plan["build"]==build and plan["recipe"]=="fillet-constant", "published radius scope changed")
    else:
        examples, signatures, copies = [], [], []
        for case in controls:
            values = set()
            for sample in case["samples"]:
                row = Inputs(sample["raw"], repair=True)
                feature, = [f for f in sample["native"]["feature_tree"] if f["name"] == "RecipeFeature"]
                value = feature["operation"]["radius_m"]
                values.add(value)
                row["observed"] = {"radius_m":value}
                examples.append(row)
                if row["signature"] not in signatures:
                    signatures.append(row["signature"])
            Require(len(values) >= 2, "constant radius control")
        bindings = Fit(examples)
        Require(set(bindings)=={"radius_m"}, "unresolved radius owner")
        for example in examples:
            copies.append(set(example["values"][bindings["radius_m"]]["mirror_deltas"]))
        mirrors = sorted(set.intersection(*copies))
        Require(len(mirrors) >= 2, "inconsistent radius copies")
        plan = dict(recipe="fillet-constant", bindings=bindings, signatures=signatures, build=build)
        candidate = dict(plan=plan, mirror_deltas=mirrors)
    matches = {}
    for case in controls + reserved:
        for sample in case["samples"]:
            row = Inputs(sample["raw"], repair=True)
            fields = Decode(plan, dict(row,build=sample["build"]))
            Require(set(mirrors) <= set(fields["radius_m"]["mirror_deltas"]), "radius copies differ")
            CompareNative("learning",fields,sample["native"])
            if sample["source"] in targets:
                matches[sample["source"]] = dict(fields=fields,checkpoint=sample["checkpoint"],
                    native=digest(sample["native"]), exposure="retained_replay")
    return dict(candidate=candidate, rule=digest(candidate), controls=[c["source"] for c in controls],
                exposure=sorted(excluded), sources=sorted({s["source"] for c in controls+reserved for s in c["samples"]}),
                training_saves=None if published else len(examples), reloaded=published is not None, retries=matches, status="needs_independent_validation",
                portable_complete=False,native_acceptance="not_established")


def ProjectWorking(entry):
    from pathlib import Path
    from hashlib import sha256
    from convert import open_document
    from OperationFields import OwnerInputs
    trial=entry["inference"]
    Require(trial["status"]=="qualified_field","radius rule unavailable")
    candidate=trial["candidate"]
    plan=candidate["plan"]
    working=trial["working"]={}
    for finding in entry["findings"]:
        pin=finding["source"]
        if "path" not in finding or pin in working or pin in trial["retries"]:
            continue
        results=working[pin]=[]
        try:
            raw=Path(finding["path"]).read_bytes()
            Require(sha256(raw).hexdigest()==pin,"working file changed")
            document=open_document(raw,source_format="solidworks.sldprt",strict=True,
                                   include_brep=False,include_tessellation=False)
            steps=[s for s in document.feature_timeline if s.attributes.get("native_type")=="Fillet"]
            Require(steps and len({s.id for s in steps})==len(steps),"ambiguous fillet identity")
        except (ValueError,TypeError,KeyError,OSError) as exc:
            results.append(dict(status="held",reason=str(exc)[:240]))
            continue
        for step in steps:
            result=dict(owner=step.id,name=step.name,rule=trial["rule"],status="held",build=None,native_acceptance="not_established")
            results.append(result)
            try:
                row=OwnerInputs(raw,document,step,True)
                Require(row["signature"] in plan["signatures"],"unseen fillet signature")
                radius=row["values"][plan["bindings"]["radius_m"]]
                expected=candidate["mirror_deltas"]
                observed=radius["mirror_deltas"]
                missing=sorted(set(expected)-set(observed))
                result.update(radius=radius,missing_mirrors=missing,status="candidate",
                              reason="layout and build unverified" if missing else "build unverified")
                if missing:
                    result["counterexample"]=dict(expected=expected,observed=observed,signature=row["signature"])
            except (TypeError,KeyError,ValueError) as exc:
                result["reason"]=str(exc)[:240]
