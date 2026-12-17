# SPDX-License-Identifier: MIT
# Locate edit-sensitive offsets without qualifying or publishing captured data.
import base64
import json


def CollectRecords(pool, report, neutral):
    if not neutral or not report["file"].lower().endswith(".sldprt"):
        return
    name = report["file"]
    if "-solidworks-" not in name:
        return
    family, role = name[:-7].rsplit("-solidworks-", 1)
    if role not in ("baseline-a", "baseline-b", "units-inch") and not role.startswith("edit-"):
        return
    rows = {}
    pool.setdefault(family, {})[role] = (report["source_sha256"], rows)
    timeline = json.loads(neutral).get("feature_timeline", {}).get("$tuple", [])
    remaining = 1024 * 1024
    for index, item in enumerate(timeline):
        definition = item.get("definition")
        if not isinstance(definition, dict):
            continue
        data = definition.get("object_data")
        field = data.get("record_data") if isinstance(data, dict) else None
        if not isinstance(field, dict) or "$bytes" not in field:
            continue
        raw = base64.b64decode(field["$bytes"], validate=True)
        if len(raw) > remaining or len(rows) >= 512:
            pool[family][role] = (report["source_sha256"], None)
            return
        remaining -= len(raw)
        rows[index] = (item.get("id"), definition.get("$type"), raw)


def BoundCase(session, packet):
    from InferenceInputs import read_json_input
    inputs = packet["inputs"]
    if "bundle" not in inputs:
        return None
    records = read_json_input(session, inputs["native.accepted"])["result"]["records"]
    role = inputs["bundle"]["binding"]["artifact"]
    proofs = [row for row in records.get("cases", {}).values()
              if row.get("bundle_artifact") == role]
    if len(proofs) != 1:
        return None
    proof, = proofs
    if (proof.get("native_verified") is not True or proof.get("verification_mode") != "fresh_process"
            or proof.get("archives") != records.get("bundles", {}).get(role)):
        return None
    return proof["case"]


def NumericSeries(case, edits):
    import math
    import struct
    if not case:
        return
    base = case.get("parameters", {})
    program = case.get("options", {}).get("program", {})
    changes = program.get("edits", [])
    for name,value in sorted(base.items()):
        selected = [k for k in edits if k.startswith("edit-" + name + "-")]
        steps = [e for e in changes if e.get("parameter") == name]
        if len(selected) != 1 or len(steps) != 1:
            continue
        after = steps[0].get("parameters", {}).get(name)
        if not all(type(v) in (float,int) and math.isfinite(v) for v in (value,after)) or value == after:
            continue
        units = {"identity":float}
        if name.endswith("_deg"):
            units["radians"] = math.radians
        if name.endswith("_mm"):
            units["metres"] = lambda v:v/1000
        for label, convert in units.items():
            baseline, edited = (struct.pack("<d", convert(v)) for v in (value,after))
            if baseline != edited:
                yield name, label, selected[0], baseline, edited


def NumericMatches(raw, ordered, series, index):
    for name,label,role,before,after in series:
        target = raw[ordered.index(role)] if before == bytes(8) else raw[0]
        needle = after if before == bytes(8) else before
        offset = target.find(needle)
        while offset >= 0:
            if all(data[offset:offset+8] == (after if k == role else before)
                   for k,data in zip(ordered,raw,strict=True)):
                yield dict(parameter=name, encoding="float64le", transform=label,
                           timeline_index=index, offset=offset, edit=role)
            offset = target.find(needle, offset+1)


def CompareRecords(pool, case):
    for family, saves in sorted(pool.items()):
        controls = ["baseline-a", "baseline-b", "units-inch"]
        edits = sorted(k for k in saves if k.startswith("edit-"))
        if not edits:
            continue
        pins = {k:v[0] for k,v in sorted(saves.items())}
        result = dict(recipe=family, sources=pins, status="held", candidates=[], skipped=0)
        if not set(controls) <= saves.keys() or len(set(pins.values())) != len(pins):
            yield dict(result, reason="distinct repeat and unit controls required")
            continue
        if any(rows is None for _,rows in saves.values()):
            yield dict(result, reason="record budget exceeded")
            continue
        ordered = controls + edits
        series = list(NumericSeries(case if case and case.get("recipe") == family else None, edits))
        result["numeric_matches"] = []
        result["layouts"] = {}
        result["probes"] = [[name, "float64le", label] for name,label,*_ in series]
        indices = sorted(set().union(*(rows.keys() for _,rows in saves.values())))
        for index in indices:
            records = [saves[k][1].get(index) for k in ordered]
            if (None in records or len({r[:2] for r in records}) != 1
                    or not records[0][0] or len({len(r[2]) for r in records}) != 1):
                result["skipped"] += 1
                continue
            raw = [r[2] for r in records]
            if series:
                from Records import digest
                result["layouts"][str(index)] = digest([records[0][:2],len(raw[0])])
            for match in NumericMatches(raw, ordered, series, index):
                if len(result["numeric_matches"]) >= 128:
                    result["reason"] = "numeric match budget exceeded"
                    break
                result["numeric_matches"].append(match)
            if "reason" in result:
                break
            previous = ()
            for offset, values in enumerate(zip(*raw, strict=True)):
                changed = ()
                if values[0] == values[1] == values[2]:
                    changed = tuple(k for k,b in zip(edits,values[3:]) if b != values[0])
                if changed != previous:
                    if changed:
                        if len(result["candidates"]) >= 256:
                            result["reason"] = "candidate budget exceeded"
                            break
                        result["candidates"].append(dict(timeline_index=index,
                            offset=offset, length=1, edits=list(changed)))
                    previous = changed
                elif changed:
                    result["candidates"][-1]["length"] += 1
            if "reason" in result:
                break
        if "reason" not in result:
            if result["candidates"]:
                result["status"] = "needs_independent_counterexample"
            else:
                result["reason"] = "no stable edit-sensitive offsets"
        yield result
