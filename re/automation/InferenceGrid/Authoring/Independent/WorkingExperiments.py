# SPDX-License-Identifier: MIT
"""Join pinned working-file evidence to existing offline experiment plans."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

AUTOMATION = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(AUTOMATION))
sys.path.insert(0, str(AUTOMATION / "InferenceGrid" / "Authoring"))
from ReaderEvidence import reader_evidence


FAMILIES = {
    "Body-Move/Copy": "move-body",
    "Scale": "scale-body",
    "Extrusion": "extrude-",
    "Revolve": "revolve-",
    "Fillet": "fillet-",
}


def FeatureSignature(row):
    attrs=row.get("attributes") or {}
    signature={key:attrs.get(key) for key in
               ("native_type","family_code","schema_code","operation_code","termination_code")}
    definition=row.get("definition") or {}
    native=signature["native_type"]
    if native in ("Cut","Draft","Mirror","Shell","Chamfer"):
        signature.update(definition=definition.get("$type"),
                         native_class=(definition.get("object_data") or {}).get("native_class"),
                         suppressed=row.get("suppressed"),owner=row.get("id"))
    return signature


def ControlRecipe(signature):
    if signature.get("suppressed") is not False or not signature.get("owner"):
        return None
    kind=(signature["native_type"],signature["definition"],signature["native_class"])
    return {
        ("Cut","HoleFeature",None):"hole-simple",
        ("Cut","NativeFeatureDefinition","moSketchHole"):"hole-simple",
        ("Draft","NativeFeatureDefinition","moDraft_c"):"draft-neutral",
        ("Mirror","NativeFeatureDefinition","moMirrorSolid_c"):"mirror-body",
        ("Shell","ShellFeature",None):"shell",
        ("Chamfer","ChamferFeature",None):"chamfer-angle-distance",
    }.get(kind)


def Build(document_bytes, receipt, plans):
    """Return proposals and holds without changing capture or exposure state."""
    if sha256(document_bytes).hexdigest() != receipt["document"]:
        raise ValueError("working document does not match its receipt")
    document = json.loads(document_bytes)
    source = document["source"]
    if source["sha256"] != receipt["sha256"]:
        raise ValueError("working source does not match its receipt")
    if not isinstance(plans, list):
        raise ValueError("experiment plans must be a list")
    rows = document.get("feature_timeline", {}).get("$tuple", [])
    issues = reader_evidence(document)["unresolved"]
    grouped = {}
    holds = [dict(reason="working-file strict read failed", evidence=error)
             for error in receipt.get("errors", [])]
    holds.extend(dict(reason="working-file learning or intake finding", evidence=finding)
                 for finding in receipt.get("findings", []) if finding.get("code") == "learning_held"
                 or finding.get("code") == "missing_component")
    if not receipt["strict"]:
        holds.append(dict(reason="working-file read is partial", evidence=None))
    for issue in issues:
        path = issue["path"]
        parts = path.split("/")
        if (len(parts) < 4 or parts[1:3] != ["feature_timeline", "$tuple"]
                or not parts[3].isdigit() or int(parts[3]) >= len(rows)):
            holds.append(dict(evidence=issue, reason="finding has no typed feature owner"))
            continue
        row = rows[int(parts[3])]
        if row.get("$type") != "FeatureStep":
            holds.append(dict(evidence=issue, reason="finding has no typed feature owner"))
            continue
        attrs = row.get("attributes") or {}
        native = attrs.get("native_type")
        signature = FeatureSignature(row)
        key = json.dumps([signature, issue["reason"]], sort_keys=True, separators=(",", ":"))
        entry = grouped.setdefault(key, dict(feature=signature, reason=issue["reason"], evidence=[]))
        occurrence = dict(path=path, feature_id=row.get("id"), finding=issue)
        if occurrence not in entry["evidence"]:
            entry["evidence"].append(occurrence)
    if any(f.get("code") == "learning_held" for f in receipt.get("findings", [])):
        for index, row in enumerate(rows):
            attrs = row.get("attributes") or {}
            if attrs.get("native_type") not in FAMILIES and not ControlRecipe(FeatureSignature(row)):
                continue
            signature = FeatureSignature(row)
            if any(entry["feature"] == signature for entry in grouped.values()):
                continue
            reason = "unmatched learning route"
            key = json.dumps([signature,reason], sort_keys=True, separators=(",",":"))
            grouped[key] = dict(feature=signature,reason=reason,evidence=[
                dict(path="/feature_timeline/$tuple/"+str(index), feature_id=row.get("id"))])
    proposals = []
    for entry in grouped.values():
        native = entry["feature"]["native_type"]
        prefix = FAMILIES.get(native)
        control=ControlRecipe(entry["feature"]) if receipt["strict"] else None
        matches = [p for p in plans if isinstance(p, dict) and isinstance(p.get("recipe"), str)
                   and (p["recipe"]==control or (prefix and p["recipe"].startswith(prefix)))]
        if control and matches:
            entry["comparison_only"]=True
            entry["hold"]="control family only, exact operation and native evidence required"
        elif not matches:
            entry["hold"] = "no existing planner route for this typed feature"
        elif len({p["recipe"] for p in matches}) != 1:
            entry["hold"] = "typed feature does not identify a unique planner recipe"
        else:
            entry["hold"] = "planner admission and independent controls remain required"
        entry["planner_candidates"] = matches
        proposals.append(entry)
    return dict(source=receipt["source"], source_sha256=receipt["sha256"],
                document_sha256=receipt["document"], reader_revision=receipt["revision"],
                container_version=source.get("container_version"), strict=receipt["strict"],
                application_build=None,
                proposals=proposals, holds=holds, capture_authorized=False,
                portable_complete=False, native_acceptance="not_established")


def PlanWorking(ctx, document_bytes, receipt):
    """Use the guarded planner with a pinned working-file document and receipt."""
    from ExperimentPlan import Plan
    if receipt["revision"] != ctx.config["pins"]["reader"]:
        raise ValueError("working-file reader revision differs from planner pin")
    result = Build(document_bytes, receipt, Plan(ctx))
    ctx.check()
    return result


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ("document", "receipt", "plans", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    document = args.document.read_bytes()
    receipt = json.loads(args.receipt.read_bytes())
    plans = json.loads(args.plans.read_bytes())
    result = Build(document, receipt, plans)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
