# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import math
from hashlib import sha256

from ReplayRetained import Object, ReadBundle, ReadBytes, Result
from Records import digest


def Require(condition, reason):
    if not condition:
        raise ValueError(reason)


def Retained(row):
    run, identity, sample, history = row
    store = run / "Store"
    result = Result(store, history["jobs"][0], "capture.catalogue.solidworks.batch")
    proof = result["result"]["records"]["cases"][identity]
    key = digest(proof["case"])
    Require(proof["native_verified"] is True and proof["verification_mode"] == "fresh_process"
            and identity == "solidworks:" + key[:16]
            and sample["case"] == dict(proof["case"], id=key[:16]), "wrong native proof")
    role = proof["bundle_artifact"]
    descriptor = result["output_artifacts"][role]
    data = Object(store, descriptor["sha256"], 256 * 1024 * 1024)
    sources = ReadBundle(data, proof["archives"])
    import json
    candidates = []
    for path in run.glob("NativeCheckpoints/*/*.json"):
        checkpoint = json.loads(ReadBytes(path))
        if checkpoint["outcomes"] == {key: None} and checkpoint["exhausted"] is None:
            Require(path.stem == digest(checkpoint), "checkpoint changed")
            candidates.append(checkpoint)
    record, = candidates
    name, = [n for n in record["files"] if n.endswith("/measurements.json")]
    path = (run / record["capture"] / name).resolve(strict=True)
    Require(path.is_relative_to(run.resolve()), "measurement path escaped run")
    raw = ReadBytes(path)
    Require(sha256(raw).hexdigest() == record["files"][name], "measurement digest changed")
    measurements = json.loads(raw)
    Require(measurements["configured_case"] == proof["case"], "wrong measured case")
    return Examples(measurements, sources, digest(record))


def Inputs(source):
    from convert import open_document
    document = open_document(source, source_format="solidworks.sldprt", strict=True,
                             include_brep=False, include_tessellation=False)
    step, = [f for f in document.feature_timeline if f.name == "RecipeFeature"]
    attrs = step.attributes
    values = {}
    for p in document.parameters:
        if p.owner_id != step.id or p.role.value != "driving" or p.provenance is None:
            continue
        spans = [s for s in p.provenance.spans if s.record_kind == "dimension-scalar" and s.length == 8]
        if len(spans) != 1 or p.value.kind.value not in ("angle", "length"):
            continue
        unit = p.attributes.get("native_unit")
        value = p.attributes.get("native_value")
        if unit not in ("m", "rad") or type(value) not in (int, float) or not math.isfinite(value):
            continue
        Require(p.name not in values, "ambiguous driving parameter")
        values[p.name] = dict(unit=unit, value=value, offset=spans[0].offset, stream=spans[0].stream)
    signature = dict(native_type=attrs["native_type"], family=attrs.get("family_code"),
                     schema=attrs.get("schema_code"), operation=attrs.get("operation_code"),
                     termination=attrs.get("termination_code"), parameters={k:v["unit"] for k,v in values.items()})
    return dict(signature=signature, values=values, owner=step.id)


def Examples(measurements, sources, checkpoint):
    obs = measurements["observations"]
    before, after = (obs["healthy_control_" + k] for k in ("before", "after"))
    Require(measurements["application"] == "SOLIDWORKS 2026" and not measurements["errors"]
            and measurements["authoring_process_id"] != measurements["reopen_process_id"]
            and before["native_sha256"] == after["native_sha256"] ==
            "d1bbca099ccac1330024619390df3c6b76320a6a6c281a5009578b2fb63e7408"
            and before["body_count"] == after["body_count"] == 1
            and math.isclose(before["volume_mm3"], after["volume_mm3"], rel_tol=1e-10)
            and math.dist(before["center_of_mass_mm"], after["center_of_mass_mm"]) < 1e-7,
            "independent reopen or stock control missing")
    saves = measurements["saves"]
    Require(len(saves) == len(sources) and set(sources) == {s["file"] for s in saves}
            == set(obs["reopened_files"]), "incomplete operation roster")
    rows = []
    for saved in saves:
        name = saved["file"]
        raw = sources[name]
        reopened = obs["reopened_files"][name]
        Require(sha256(raw).hexdigest() == saved["sha256"] and not saved["save_errors"]
                and not reopened["open_status"]["errors"], "save or reopen refused")
        feature, = [f for f in reopened["feature_tree"] if f["name"] == "RecipeFeature"]
        Require(not feature["suppressed"] and not feature["error_code"], "invalid operation")
        operation = feature["operation"]
        truth = {k:v for k,v in operation.items() if k.endswith(("_rad", "_m")) and type(v) in (float,int)}
        result = Inputs(raw)
        Require(result == Inputs(raw), "unstable operation read")
        rows.append(dict(file=name, source=saved["sha256"], checkpoint=checkpoint,
                         build=measurements["exact_application_build"], observed=truth, **result))
    return rows


def Fit(rows):
    rules = {}
    for field in sorted(rows[0]["observed"]):
        expected = {r["observed"][field] for r in rows}
        if len(expected) < 2:
            continue
        candidates = [key for key in rows[0]["values"] if all(
            key in r["values"] and field.endswith("_" + r["values"][key]["unit"])
            and math.isclose(r["values"][key]["value"], r["observed"][field],
                             rel_tol=1e-11, abs_tol=1e-13) for r in rows)]
        if len(candidates) == 1:
            rules[field] = candidates[0]
    Require(len(set(rules.values())) == len(rules), "one dimension aliases multiple fields")
    return rules


def Decode(rule, row):
    Require(row["signature"] in rule["signatures"] and row["build"] == rule["build"], "outside trained scope")
    Require(all(row["values"][key]["unit"] == field.rsplit("_", 1)[1] for field,key in rule["bindings"].items()), "inconsistent field units")
    return {field: row["values"][key] for field,key in rule["bindings"].items()}


def Verify(rule, rows):
    results = []
    for row in rows:
        decoded = Decode(rule, row)
        for field, scalar in decoded.items():
            Require(math.isclose(scalar["value"], row["observed"][field], rel_tol=1e-11, abs_tol=1e-13),
                    "independent operation mismatch: " + field)
        results.append(dict(source=row["source"], owner=row["owner"], fields=decoded, checkpoint=row["checkpoint"]))
    return results
