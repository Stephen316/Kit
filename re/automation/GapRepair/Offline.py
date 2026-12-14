import json
from pathlib import Path
from tempfile import TemporaryDirectory

from CatalogueReplay import capture_inputs, sha256
from CodecPatch import snapshot
from GapRepair.Baseline import baseline
from GapRepair.BatchProbe import batch_probe
from GapRepair.FailureEvidence import failure_details
from GapRepair.Groups import findings, witnesses
from ReaderEvidence import reader_evidence


def native_comparisons(result):
    evidence = (result or {}).get("native_source_evidence") or {}
    return {row["path"]: row for row in evidence.get("comparisons", ())}


def comparison_rows(before, baseline, rule, paths, after=None, candidate=None):
    original = failure_details(before, baseline, rule, paths)
    revised = (
        {row["path"]: row for row in failure_details(after, candidate, rule, paths)}
        if after is not None else {}
    )
    former_native, revised_native = native_comparisons(before), native_comparisons(after)
    rows = []
    for row in original:
        path = row["path"]
        updated = revised.get(path)
        if updated is not None and row["expected"]["kind"] == "measurement":
            owner = path.partition("/definition/")[0] + "/name"
            previous_name = former_native.get(owner, {}).get("name")
            current_name = revised_native.get(owner, {}).get("name")
            original_measurement = former_native[path]
            replayed_measurement = revised_native.get(path)
            status = updated["comparison"]["status"]
            if previous_name != current_name and current_name is not None:
                status = "different_source_feature"
            elif (replayed_measurement is None or previous_name is None
                    or current_name is None or any(
                        original_measurement.get(field) != replayed_measurement.get(field)
                        for field in ("scope", "native_mm", "relative_tolerance", "absolute_tolerance_mm")
                    )):
                status = "no_comparable_observation"
            updated = {**updated, "expected": row["expected"],
                       "comparison": {**row["comparison"], "status": status}}
        rows.append({"path": path, "before": row, "after": updated})
    return rows


def compare(key, before, baseline, candidate, bound):
    original = findings(before, baseline)
    rule, paths = original[key]

    def rejected(error):
        return {"matched_offline": False, "reader_error": error,
                "comparisons": comparison_rows(before, baseline, rule, paths)}

    if isinstance(candidate, dict) and set(candidate) == {"error"}:
        return rejected(candidate["error"])
    if (
        not isinstance(candidate, dict) or candidate.get("$type") != "CadDocument"
        or not isinstance(candidate.get("source"), dict)
        or candidate["source"].get("sha256") != bound["source_sha256"]
        or baseline and candidate.get("source") != baseline.get("source")
    ):
        return rejected("invalid_document_identity")
    try:
        evidence = reader_evidence(candidate, native_evidence=bound)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return rejected("invalid_document_structure")
    after = {"status": "unresolved", "unresolved": evidence["unresolved"],
             "native_source_evidence": evidence["native_source_evidence"]}
    revised = findings(after, candidate)
    regressions = [
        gap for gap, (_, paths) in revised.items()
        if len(paths) > len(original.get(gap, ({}, []))[1]) and baseline
    ]
    if not baseline:
        regressions.extend(
            gap for gap, (rule, _) in revised.items()
            if rule["reason"] in {"native_source_comparison_mismatch", "uninterpreted_native_code"}
        )
    lost = witnesses(before) - witnesses(after)
    comparisons = comparison_rows(before, baseline, rule, paths, after, candidate)
    corroborated = (
        bound["independent"] and rule["reason"] == "native_source_comparison_mismatch"
        and bool(comparisons) and all(
            row["before"]["expected"]["kind"] == "measurement"
            and row["after"]["comparison"]["status"] == "matched"
            for row in comparisons
        )
    )
    return {
        "target_before": len(original[key][1]), "target_after": len(revised.get(key, ({}, []))[1]),
        "new_or_increased_gaps": sorted(regressions), "lost_native_matches": sum(lost.values()),
        "candidate_sha256": sha256(json.dumps(candidate, sort_keys=True).encode()),
        "comparisons": comparisons,
        "independent_target_match": corroborated,
        "matched_offline": key not in revised and not regressions and not lost
                           and (rule["reason"] != "native_source_comparison_mismatch" or corroborated),
    }


def verify_group(key, group, cases, store, replacements, image, base, stop, *, cache=None, identity=None):
    probe = Path(__file__).with_name("ReadSaved.py").resolve()
    outcomes = []
    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        tree = folder / "sdk"
        tree.mkdir()
        snapshot(tree, base)
        for module, content in replacements.items():
            (tree / module).write_text(content, encoding="utf-8", newline="\n")
        planned = [(case, entry) for case, members in group["cases"].items() for entry in members]
        control = None
        control_baseline = None
        control_source = None
        ordered = dict(group["cases"]) | {identity: [] for identity in cases if identity not in group["cases"]}
        for case, members in ordered.items():
            if stop():
                raise InterruptedError("offline replay paused")
            _, _, _, sources, bounds, _, _ = capture_inputs(cases[case], store)
            member_names = {entry["file"] for entry in members}
            for name in sorted(sources.keys() - member_names):
                if stop():
                    raise InterruptedError("offline replay paused")
                raw, bound = sources[name], bounds[name]
                result, neutral = baseline(raw, name, bound, cache, identity)
                if neutral is None or not witnesses(result):
                    continue
                document = json.loads(neutral)
                if key in findings(result, document):
                    continue
                control = {"case": case, "source_sha256": bound["source_sha256"]}
                control_source = raw
                control_baseline = document
                break
            if control is not None:
                break
        with batch_probe(tree, image, probe) as replay:
            if control is not None:
                if stop():
                    raise InterruptedError("offline replay paused")
                control["unchanged"] = replay(control_source) == control_baseline
            active_case = None
            if control is None or control["unchanged"]:
                for case, entry in planned:
                    if stop():
                        raise InterruptedError("offline replay paused")
                    if case != active_case:
                        _, _, _, sources, bounds, _, _ = capture_inputs(cases[case], store)
                        active_case = case
                    name = entry["file"]
                    bound = bounds[name]
                    raw = sources[name]
                    if sha256(raw) != entry["sha256"]:
                        raise ValueError("saved source changed since grouping")
                    old, neutral = baseline(raw, name, bound, cache, identity)
                    candidate = replay(raw)
                    outcome = compare(key, old, json.loads(neutral) if neutral else {}, candidate, bound)
                    outcomes.append({"case": case, "source_sha256": bound["source_sha256"], **outcome})
                    if not outcome["matched_offline"]:
                        break
    if any(not item["matched_offline"] for item in outcomes) or control and not control["unchanged"]:
        status = "refuted"
    elif control and outcomes and all(item["independent_target_match"] for item in outcomes):
        status = "offline_candidate"
    else:
        status = "needs_evidence"
    return {"status": status, "archives": outcomes, "control": control,
            "planned_archives": len(planned), "coverage_complete": len(outcomes) == len(planned),
            "native_acceptance": "not_established", "portable_complete": False}
