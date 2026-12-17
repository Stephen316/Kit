# SPDX-License-Identifier: MIT
"""Route unresolved working-file cut owners into offline P04 control selection."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

AUTOMATION = Path(__file__).resolve().parents[3]
if str(AUTOMATION) not in sys.path:
    sys.path.insert(0, str(AUTOMATION))
from ReaderEvidence import reader_evidence, root_sketch_rows


SIGNATURE_FIELDS = ("native_type", "family_code", "schema_code", "operation_code", "termination_code")
OWNER_GAPS = {
    "direction_frame_operation_require_independent_evidence", "uninterpreted_native_code",
    "native_only_record", "missing_feature_definition",
}


def IsCut(signature):
    return (
        signature["native_type"] == "Extrusion"
        and signature["family_code"] == 458
        and signature["operation_code"] == 2
        and signature["schema_code"] in (64, 192)
        and signature["termination_code"] in (0, 1)
    )


def CutFindings(document_bytes, receipt):
    if not receipt["strict"]:
        return []
    if sha256(document_bytes).hexdigest() != receipt["document"]:
        raise ValueError("working cut document changed")
    document = json.loads(document_bytes)
    source = document["source"]
    if source["sha256"] != receipt["sha256"]:
        raise ValueError("working cut source changed")
    if source["format_id"] != "solidworks.sldprt" or (receipt.get("projection") or {}).get("slot") == "P04":
        return []
    _, rows = root_sketch_rows(document)
    candidates = {}
    seen = set()
    for index, row in enumerate(rows):
        if row.get("$type") != "FeatureStep" or row.get("operation") != {"$enum": "BooleanOperation", "value": "cut"}:
            continue
        attributes = row.get("attributes") or {}
        signature = {key: attributes.get(key) for key in SIGNATURE_FIELDS}
        if not IsCut(signature) or type(attributes.get("native_object_id")) is not int:
            continue
        spans = (row.get("provenance") or {}).get("spans", {}).get("$tuple", [])
        records = [span for span in spans
                   if span.get("stream") == "Contents/Config-0-ResolvedFeatures"
                   and span.get("record_kind") == "feature-record"]
        if len(records) != 1 or row["id"] in seen:
            continue
        seen.add(row["id"])
        candidates[index] = dict(source=source["sha256"], document=receipt["document"],
                                 reader_revision=receipt["revision"], owner=row["id"],
                                 object_id=attributes["native_object_id"], feature=signature, evidence=[])
    if not candidates:
        return []
    for issue in reader_evidence(document)["unresolved"]:
        parts = issue["path"].split("/")
        if (len(parts) >= 5 and parts[1:3] == ["feature_timeline", "$tuple"] and parts[3].isdigit()
                and issue["reason"] in OWNER_GAPS):
            candidate = candidates.get(int(parts[3]))
            if candidate is not None:
                candidate["evidence"].append(dict(path=issue["path"], reason=issue["reason"]))
    for candidate in candidates.values():
        candidate.update(working_path=receipt["source"],alternatives=["P04"],
                         reason="conditional cut termination and depth require independent verification")
    return [candidate for candidate in candidates.values() if candidate["evidence"]]


def PlanWorkingCut(spec, findings, db, *, revision, state, groups, used, claimed):
    if not findings:
        return {}
    from CaseEvidence import CaseEvidence
    from ConditionalChallenge import CutTokens, conditional
    from PlanChallenges import choose, observed
    from ProgressCapture import CaseKey, Guard, PreviouslyPlanned, Worktree
    from QualifiedRead import LoadProof, ReadBytes, Require

    Require(all(IsCut(f["feature"]) and f["evidence"] and
                f["reader_revision"] == spec["working_reader"]["revision"] for f in findings),
            "working cut findings are outside the pinned owner scope")
    validation = Path(spec["validation"])
    raw = ReadBytes(validation)
    Require(sha256(raw).hexdigest() == spec["validation_sha256"], "changed cut validation")
    report = json.loads(raw)
    baseline = spec["baseline"]
    Require(report["baseline"] == baseline, "different cut validation baseline")
    gap = report["held"]["P04"]
    Require(gap["reason"] == "new disjoint native validation cases required" and gap["required_cases"] == 2
            and not gap["compared"] and not gap["failures"], "cut has no empty independent validation gap")
    record = LoadProof(db, baseline, "P04")
    supervisor = Path(record["supervisor"])
    status = supervisor.parent / "Status.json"
    frozen = ReadBytes(status)
    snapshot = sha256(frozen).hexdigest()
    Require(snapshot == record["registry"]["snapshot"] and state == json.loads(frozen), "changed cut capture guard")
    capture = Path(state["source_root"])
    Worktree(capture, state["source_pin"])
    reader_path = str(Path(record["reader"]) / "src")
    if reader_path not in sys.path:
        sys.path.insert(0, reader_path)
    row = next((r for group in groups.values() for r in group if r[2]["case"]["recipe"] == "P04"), None)
    Require(row is not None, "no retained cut controls")
    control = CaseEvidence(row)
    Require(all(sample["build"] == spec["build"] for sample in control["samples"]), "different cut control build")
    values, missing = observed(control, ["P04"], record)
    Require(missing, "cut does not need conditional controls")
    args = SimpleNamespace(revision=revision, store=Path(spec["store"]))
    proof = conditional(args, db, baseline, record, control, missing, quiet=True,
                        cache_directory=spec.get("p04_replay_cache"),source_pins={f["source"] for f in findings})

    exclusions = set(used)
    for case in claimed:
        if case["recipe"] == "P04":
            exclusions.update(CutTokens(case))
    for cohort in state["cohorts"]:
        plan = ReadBytes(Path(cohort["run"]) / "AuthoringPlan.json")
        Require(sha256(plan).hexdigest() == cohort["hashes"]["AuthoringPlan.json"], "changed cut cohort")
        for sample in json.loads(plan)["samples"].values():
            if sample["application"] == "solidworks" and sample["case"]["recipe"] == "P04":
                exclusions.update(CutTokens(sample["case"]))
    cases = choose(row, exclusions, cut=True)
    for candidate in cases:
        case = candidate["selection"]["case"]
        PreviouslyPlanned(state, case)
        Require(all(CaseKey(case) != CaseKey(old) for old in claimed), "claimed cut case")
    if cases:
        helper = Path(__file__).with_name("ReplayChallenges.py")
        hashes = json.loads(subprocess.check_output(
            [sys.executable, "-I", "-B", helper], cwd=capture, timeout=120,
            input=json.dumps(dict(revision=state["source_pin"], cases=cases)).encode(),
        ))
        for candidate, pin in zip(cases, hashes, strict=True):
            candidate["capture_plan_digest"] = pin
    feature = row[2]["feature"]
    result_status, reason = "held", "no disjoint executable cut control available"
    if len(cases) == gap["required_cases"]:
        try:
            Guard(supervisor, snapshot, feature, "P04")
        except ValueError as exc:
            reason = str(exc)
        else:
            result_status, reason = "prepared", "native owner admission required"
    Require(ReadBytes(status) == frozen and ReadBytes(validation) == raw, "cut planning inputs changed")
    Worktree(capture, state["source_pin"])
    return dict(proof, recipe="P04", status=result_status, reason=reason, findings=findings, cases=cases,
                source=control["source"], observed=values, missing=missing, revision=revision,
                baseline=baseline, validation=spec["validation_sha256"], snapshot=snapshot,
                capture_revision=state["source_pin"], capture_authorized=False, native_acceptance="not_established")


def BindCut(doc, replay):
    value=doc["cut_read"]
    if value.get("status")=="held":
        return value
    pin=doc["sha256"]
    owners=[f for f in replay["findings"] if f["source"]==pin and f["document"]==doc["document"]
            and f["object_id"]==value["owner"] and f["feature"]["termination_code"]==value["end_condition"]]
    if len(owners)!=1 or sha256(Path(doc["source"]).read_bytes()).hexdigest()!=pin:
        return dict(status="held",reason="cut source or owner not uniquely bound")
    match=replay.get("working_matches",{}).get(pin)
    if match and any(match.get(k)!=v for k,v in value.items()):
        return dict(status="held",reason="working and retained cut fields differ")
    return dict(status="retained_native_match" if match else "provisional",owner=owners[0]["owner"],
                termination="blind" if value["end_condition"]==0 else "through_all",
                depth_m=value["depth_m"],source=pin,replay=replay["replay_sha256"],
                checkpoint=match["checkpoint"] if match else None,registry_admission=False,
                native_acceptance="not_established")
