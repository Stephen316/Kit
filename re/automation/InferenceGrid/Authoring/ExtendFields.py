# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
import math
import struct
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile

from OperationFields import Require
from ReplayRetained import Object, ReadBundle, ReadBytes, Result, SourceKey
from Records import digest
from RetainedCycle import Publish


# The semantic target comes from a native API operation rather than from the authored input.
FIELDS = {
    "hole-simple": ("diameter_m", "m", "Cut"),
    "move-body": ("translation_x_m", "m", "Body-Move/Copy"),
    "scale-body": ("factor", "1", "Scale"),
}


def Measurement(recipe, reopened):
    operation = reopened["operation"]
    if recipe == "hole-simple":
        Require(reopened["type"] == "SketchHole" and operation["kind"] == "simple_hole"
                and operation["type"] in (0, 1)
                and (operation["depth_m"] > 0 if operation["type"] == 0 else operation["depth_m"] == 0)
                and operation["reverse_direction"] is False and operation["draft"] is False
                and operation["feature_scope"] is True and operation["auto_select"] is False
                and operation["scope_body_count"] == 1, "outside simple hole scope")
        value = operation["diameter_m"]
        Require(type(value) in (float, int) and math.isfinite(value) and value > 0,
                "invalid measured hole diameter")
        return float(value)
    if recipe == "move-body":
        x, y, z = operation["translation_m"]
        Require(operation["kind"] == "move_body" and operation["transform_type"] == 1
                and operation["copy"] is False and operation["body_count"] == 1
                and operation["has_transform_reference"] is False
                and operation["has_translation_vertex"] is False
                and operation["rotation_origin_m"] == [0, 0, 0]
                and y == z == 0, "outside single-axis move scope")
        value = x
    else:
        Require(operation["kind"] == "scale_body" and operation["scale_type"] == 1
                and operation["uniform"] is True
                and operation["has_coordinate_system"] is False
                and operation["source_body"]["body_count"] == 1, "outside uniform origin scale scope")
        value = operation["factor"]
    Require(type(value) in (float, int) and math.isfinite(value) and value != 0
            and (recipe != "scale-body" or value > 0), "invalid measured field")
    return float(value)


def Evidence(row):
    run, identity, sample, history = row
    root = run.resolve(strict=True)
    store = root / "Store"
    capture = Result(store, history["jobs"][0], "capture.catalogue.solidworks.batch")
    records = capture["result"]["records"]
    proof = records["cases"][identity]
    case = proof["case"]
    key = digest(case)
    Require(records["application"] == "solidworks" and proof["native_verified"] is True
            and proof["verification_mode"] == "fresh_process" and identity == "solidworks:" + key[:16]
            and sample["case"] == dict(case, id=key[:16]), "wrong retained proof")
    role = proof["bundle_artifact"]
    descriptor = capture["output_artifacts"][role]
    data = Object(store, descriptor["sha256"], 256 * 1024 * 1024)
    Require(len(data) == descriptor["size_bytes"] and proof["archives"] == records["bundles"][role],
            "archive bundle changed")
    sources = ReadBundle(data, proof["archives"])
    candidates = []
    for checkpoint in sorted(root.glob("NativeCheckpoints/*/*.json")):
        record = json.loads(ReadBytes(checkpoint))
        if record["outcomes"] == {key: None} and record["exhausted"] is None:
            Require(checkpoint.stem == digest(record), "checkpoint changed")
            candidates.append(record)
    Require(len(candidates) == 1, "expected one accepted checkpoint")
    record, = candidates
    name, = [name for name in record["files"] if name.endswith("/measurements.json")]
    path = (root / record["capture"] / name).resolve(strict=True)
    Require(path.is_relative_to(root), "measurement escaped the retained run")
    raw = ReadBytes(path)
    Require(sha256(raw).hexdigest() == record["files"][name], "measurement digest changed")
    measured = json.loads(raw)
    Require(measured["configured_case"] == case and measured["recipe_id"] == case["recipe"]
            and measured["application"] == "SOLIDWORKS 2026" and not measured["errors"]
            and measured["authoring_process_id"] != measured["reopen_process_id"], "missing independent reopen")
    observations = measured["observations"]
    before, after = (observations["healthy_control_" + suffix] for suffix in ("before", "after"))
    Require(before["native_sha256"] == after["native_sha256"] == record["stock_control_sha256"]
            == "d1bbca099ccac1330024619390df3c6b76320a6a6c281a5009578b2fb63e7408"
            and before["body_count"] == after["body_count"] == 1
            and math.isclose(before["volume_mm3"], after["volume_mm3"], rel_tol=1e-10)
            and math.dist(before["center_of_mass_mm"], after["center_of_mass_mm"]) < 1e-7,
            "stock control failed")
    reopens = observations["reopened_files"]
    saves = measured["saves"]
    Require(len(saves) == len(sources) and set(sources) == set(reopens)
            == {item["file"] for item in saves}, "archive roster changed")
    results = []
    for item in saves:
        name = item["file"]
        raw = sources[name]
        reopened = reopens[name]
        Require(sha256(raw).hexdigest() == item["sha256"] and not item["save_errors"]
                and not reopened["open_status"]["errors"] and reopened["body_count"] == 1,
                "native save or reopen failed")
        feature, = [f for f in reopened["feature_tree"] if f["name"] == "RecipeFeature"]
        Require(not feature["suppressed"] and not feature["error_code"], "invalid native feature")
        results.append((raw, item["sha256"], Measurement(case["recipe"], feature)))
    return measured["exact_application_build"], digest(record), results


def HoleProfile(document, owner):
    attrs = owner.attributes
    profile_id = attrs.get("profile_native_id")
    Require(attrs.get("native_type") == "Cut" and attrs.get("family_code") == 458
            and attrs.get("operation_code") == 2 and profile_id is not None
            and profile_id in attrs.get("native_dependencies", ()), "expected linked sketch hole")
    profiles = [step for step in document.feature_timeline
                if step.attributes.get("native_object_id") == profile_id]
    Require(len(profiles) == 1 and profiles[0].attributes.get("native_type") == "Sketch",
            "expected one owned hole profile")
    profile, = profiles
    drivers = [parameter for parameter in document.parameters if parameter.owner_id == profile.id
               and parameter.attributes.get("dimension_kind") == "diameter"]
    Require(len(drivers) == 1, "expected one hole diameter driver")
    driver, = drivers
    operands = driver.attributes.get("native_operands", ())
    Require(driver.attributes.get("native_role") == "driving"
            and driver.attributes.get("native_unit") == "m"
            and len(operands) == 1 and operands[0].get("kind_code") == 33082
            and operands[0].get("entity_index") == 0
            and driver.provenance is not None and len(driver.provenance.spans) == 1,
            "hole diameter lacks its circular owner")
    scalar, = driver.provenance.spans
    Require(scalar.record_kind == "dimension-scalar" and scalar.length == 8,
            "expected typed hole diameter scalar")
    return profile, scalar


def Record(raw, recipe):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive

    document = open_document(raw, source_format="solidworks.sldprt", strict=True,
                             include_brep=False, include_tessellation=False)
    features = [f for f in document.feature_timeline if f.name == "RecipeFeature"]
    Require(len(features) == 1, "ambiguous feature owner")
    owner, = features
    Require(owner.attributes.get("native_type") == FIELDS[recipe][2] and owner.provenance is not None
            and len(owner.provenance.spans) == 1, "feature ownership differs")
    record, anchor = HoleProfile(document, owner) if recipe == "hole-simple" else (owner, None)
    Require(record.provenance is not None and len(record.provenance.spans) == 1,
            "expected one field record")
    span, = record.provenance.spans
    Require(span.record_kind == "feature-record" and span.stream == "Contents/Config-0-ResolvedFeatures",
            "expected resolved feature record")
    stream = SldprtArchive.from_bytes(raw).streams[span.stream]
    Require(0 < span.length <= 1024 * 1024 and 0 <= span.offset <= len(stream) - span.length,
            "invalid feature span")
    if anchor is not None:
        Require(anchor.stream == span.stream and span.offset <= anchor.offset <= span.offset + span.length - 8,
                "hole diameter crossed the owned profile record")
    return owner.id, span, stream[span.offset:span.offset + span.length], anchor


def Positions(data, value):
    needle = struct.pack("<d", value)
    offsets = set()
    offset = data.find(needle)
    while offset != -1:
        offsets.add(offset)
        offset = data.find(needle, offset + 1)
    return offsets


def Decode(rule, raw, build, *, working_move=None):
    recipe = rule["recipe"]
    field, unit, native_type = FIELDS[recipe]
    Require(build == rule["build"] and set(rule["bindings"]) == {field}, "outside trained scope")
    desc = rule["bindings"][field]
    Require(desc["encoding"] == "f64le" and desc["unit"] == unit and desc["native_type"] == native_type,
            "unsupported binding")
    owner, span, data, anchor = working_move(raw) if working_move and recipe == "move-body" else Record(raw, recipe)
    offsets = desc["relative_offsets"].get(str(span.length), [])
    Require(len(offsets) >= 2 and sorted(set(offsets)) == offsets
            and all(type(offset) is int and 0 <= offset <= len(data) - 8 for offset in offsets),
            "unsupported record length or scalar copies")
    Require(anchor is None or anchor.offset - span.offset in offsets, "missing hole diameter driver copy")
    value = struct.unpack_from("<d", data, offsets[0])[0]
    Require(math.isfinite(value) and value != 0 and (recipe == "move-body" or value > 0)
            and all(data[offset:offset + 8] == data[offsets[0]:offsets[0] + 8] for offset in offsets),
            "operation scalar copies disagree")
    return {field: dict(value=value, unit=unit, owner=owner, stream=span.stream,
                        offsets=[span.offset + offset for offset in offsets])}


def Compare(rule, built, checkpoint, files):
    field = FIELDS[rule["recipe"]][0]
    projections = []
    for raw, source, value in files:
        result = Decode(rule, raw, built)
        Require(result == Decode(rule, raw, built), "unstable operation read")
        Require(result[field]["value"] == value, "independent measured scalar differs")
        projections.append(dict(checkpoint=checkpoint, source=source, fields=result))
    return projections


def Check(rule, row):
    build, checkpoint, files = Evidence(row)
    return Compare(rule, build, checkpoint, files)


def Learn(key, rows, folder):
    report = dict(status="held", bindings={}, training_cases=0, validation_cases=0,
                  validated_files=0, native_acceptance="not_established")
    if key not in FIELDS:
        return dict(report, reason="no implemented semantic extractor for this scope")
    rows = list(rows)
    location = Path(folder)
    location.mkdir(parents=True, exist_ok=True)
    receipt = location / (key + ".learned.json")
    try:
        roster = [list(SourceKey(row)) for row in rows]
        Require(len(roster) >= 4 and len({tuple(item) for item in roster}) == len(roster),
                "insufficient unique controlled cases")
        build, training_checkpoint, files = Evidence(rows[0])
        train_values = {value for _, _, value in files}
        Require(len(train_values) >= 2, "training lacks an independently measured edit")
        prior_hashes = {source for _, source, _ in files}
        Require(len(prior_hashes) == len(files), "duplicate training archives")
        by_length = {}
        for raw, _, value in files:
            _, span, data, anchor = Record(raw, key)
            offsets = Positions(data, value)
            Require(anchor is None or anchor.offset - span.offset in offsets,
                    "measured diameter differs from the owned driver")
            if span.length in by_length:
                by_length[span.length] &= offsets
            else:
                by_length[span.length] = offsets
        Require(all(len(offsets) >= 2 for offsets in by_length.values()),
                "no stable mirrored scalar in the owned record")
        field, unit, native_type = FIELDS[key]
        binding = dict(encoding="f64le", unit=unit, native_type=native_type,
                       relative_offsets={str(k): sorted(v) for k, v in by_length.items()})
        rule = dict(recipe=key, build=build, bindings={field: binding})
        Publish(location / (key + ".candidate.json"),
                dict(rule=rule, source=roster[0], checkpoint=training_checkpoint))
        report["training_cases"] = 1
        checkpoints = {training_checkpoint}
        distinct_values = set()
        verified = []
        for source_key, row in zip(roster[1:], rows[1:], strict=True):
            current_build, checkpoint, observed = Evidence(row)
            hashes = {source for _, source, _ in observed}
            Require(len(hashes) == len(observed) and not hashes & prior_hashes
                    and checkpoint not in checkpoints, "case evidence was reused")
            prior_hashes.update(hashes)
            checkpoints.add(checkpoint)
            values = {value for _, _, value in observed}
            holdout = values.isdisjoint(train_values) and len(values) >= 2
            results = Compare(rule, current_build, checkpoint, observed)
            if holdout:
                report["validation_cases"] += 1
                distinct_values.update(values)
            report["validated_files"] += len(results)
            verified.append(dict(source=source_key, holdout=holdout, files=results))
        Require(report["validation_cases"] >= 2 and len(distinct_values) >= 3, "too few disjoint numeric holdouts")
        report.update(status="active", bindings={field: binding}, rule=rule, evidence=verified)
    except (ValueError, KeyError, TypeError, OSError, BadZipFile, struct.error) as error:
        report["reason"] = str(error)
    Publish(receipt, report)
    return report
