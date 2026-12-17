# SPDX-License-Identifier: MIT
"""Plan discriminating discovery comparisons, never qualify or submit captures."""
from Records import digest

RULE = "catalogue-discovery-edits@1"


def DiscoveryRows(plan, verified, submission, jobs, records):
    execution = records.get("execution", {})
    if (plan.get("mode") != "discovery" or execution.get("rule_version") != RULE
            or execution.get("tool_version") != plan["source_revision"]
            or execution.get("fingerprint") != jobs[-1]["fingerprint"]
            or len(submission["samples"]) != 1):
        return
    key, = submission["samples"]
    if key not in verified:
        return
    case = plan["samples"][key]["case"]
    for row in records.get("edit_differentials", []):
        if row["recipe"] == case["recipe"] and row["status"] == "needs_independent_counterexample":
            yield key, jobs[-1]["result"], row


def PlanContrasts(rows):
    groups = {}
    projections = {}
    seen = set()
    for key, result, row in sorted(rows, key=lambda x:x[:2]):
        pins = set(row["sources"].values())
        if not pins or seen & pins or len(pins) != len(row["sources"]):
            continue
        seen.update(pins)
        for probe in row.get("probes", []):
            parameter, encoding, transform = probe
            scope = (row["recipe"], parameter, encoding, transform)
            matches = {(m["timeline_index"],m["offset"]) for m in row["numeric_matches"]
                       if [m["parameter"],m["encoding"],m["transform"]] == probe}
            projection = row.get("operation_projection", {})
            if (projection.get("status") == "matched" and projection["parameter"] == parameter
                    and projection["transform"] == transform and projection["saves"] == len(pins)
                    and tuple(projection["location"]) in matches):
                projections.setdefault(scope,{})[key] = (projection["field"],tuple(projection["location"]))
            groups.setdefault(scope, {})[key] = (result,row["layouts"],matches)
    for scope, cases in sorted(groups.items()):
        seeds = [k for k,(_,_,hits) in cases.items() if len(hits) > 1]
        if not seeds:
            continue
        seed = min(seeds, key=lambda k:(-len(cases[k][2]),k))
        _, layout, initial = cases[seed]
        remaining = initial.copy()
        steps = []
        available = set(cases) - {seed}
        while len(remaining) > 1:
            ranked = []
            for key in sorted(available):
                _, other, hits = cases[key]
                if any(other.get(str(i)) != layout[str(i)] for i,_ in remaining):
                    continue
                keep = remaining & hits
                if 0 < len(keep) < len(remaining):
                    ranked.append((len(keep),key,keep))
            if not ranked:
                break
            _,key,keep = min(ranked)
            steps.append(dict(sample=key, excluded=sorted(remaining-keep)))
            available.remove(key)
            remaining = keep
        contradictions = []
        for key in sorted(available):
            _, other, hits = cases[key]
            if (all(other.get(str(i)) == layout[str(i)] for i,_ in remaining)
                    and not hits.intersection(remaining)):
                contradictions.append(key)
        evidence = {k:v[0] for k,v in sorted(cases.items())}
        projected = projections.get(scope,{})
        agreement = {}
        if projected.keys() == cases.keys() and len(set(projected.values())) == 1 and not contradictions:
            field, location = projected[seed]
            if location in remaining:
                agreement = dict(operation_field=field, reader_location=location)
        yield dict(**agreement,recipe=scope[0], parameter=scope[1], encoding=scope[2], transform=scope[3],
                   seed=seed, results=evidence, steps=steps, remaining=sorted(remaining),
                   evidence_sha256=digest([scope,evidence]), qualified=False,
                   contradictions=contradictions,
                   next_action="investigate_conflicting_evidence" if contradictions
                               else "independent_validation_required" if len(remaining)==1 or agreement
                               else "distinct_control_or_loader_evidence_required")
