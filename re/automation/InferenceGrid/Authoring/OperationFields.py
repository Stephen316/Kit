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


def Retained(row, repair=False, observer=None):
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
    return Examples(measurements, sources, digest(record), repair, observer)


def RefineAngle(source, step, parameter):
    import re
    import struct
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    if step.attributes.get("native_type") not in ("Revolve", "Draft", "Chamfer"):
        return None
    if parameter.value.unit != "deg" or parameter.attributes.get("native_value") is not None:
        return None
    label = re.fullmatch(r"([0-9]+)(?:\.([0-9]{1,10}))?\s*(?:\u00b0|deg)", parameter.attributes.get("source_text", "").strip())
    if not label or not step.provenance or len(step.provenance.spans) != 1:
        return None
    span, = step.provenance.spans
    if span.record_kind != "feature-record" or span.stream != "Contents/Config-0-ResolvedFeatures":
        return None
    data = SldprtArchive.from_bytes(source).streams[span.stream]
    start, end = span.offset, span.offset + span.length
    if not 0 <= start < end <= len(data):
        return None
    named = [s for s in ParseScalars(data, ParseNames(data))
             if s.name == parameter.name and start < s.name_offset < s.value_offset <= end - 8]
    if len(named) != 1:
        return None
    scalar, = named
    if scalar.role != "native" or scalar.object_id is None or not 0 < scalar.value < math.tau:
        return None
    degrees = math.degrees(scalar.value)
    if not label[2] and step.attributes.get("native_type") != "Draft":
        return None
    tolerance = 0.5 * 10 ** -len(label[2] or "00")
    if abs(degrees - parameter.value.value) > tolerance + 4 * math.ulp(degrees):
        return None
    needle = struct.pack("<d", scalar.value)
    hits = [m.start() for m in re.compile(re.escape(needle)).finditer(data, start, end)]
    if len(hits)>2 and step.attributes.get("native_type")=="Revolve":
        peers = sorted((s for s in ParseScalars(data, ParseNames(data))
                        if start < s.name_offset < s.value_offset <= end-8 and s.value == scalar.value),
                       key=lambda s:s.value_offset)
        if (len(peers)!=2 or len(hits)!=4 or {s.name for s in peers}!={"D1","D2"}
                or any(s.role!="native" or s.object_id is None for s in peers)
                or len({s.object_id for s in peers})!=2
                or hits[::2]!=[s.value_offset for s in peers] or hits[1]>=peers[1].name_offset
                or hits[1]-hits[0]!=hits[3]-hits[2]):
            return None
        return dict(unit="rad", value=scalar.value, offset=scalar.value_offset, stream=span.stream,
                    mirror_delta=hits[1]-hits[0], paired=True)
    first = data.find(needle, start, end)
    second = data.find(needle, first + 8, end)
    if first != scalar.value_offset or second < 0 or data.find(needle, second + 8, end) >= 0:
        return None
    if not label[2] and second - first != 538:
        return None
    return dict(unit="rad", value=scalar.value, offset=first, stream=span.stream, mirror_delta=second-first)


def Radius(source, step, parameter):
    import re
    import struct
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    if step.attributes.get("native_type") != "Fillet" or parameter.name != "D1":
        return None
    if parameter.value.unit != "mm" or not step.provenance or len(step.provenance.spans) != 1:
        return None
    span, = step.provenance.spans
    if span.record_kind != "feature-record" or span.stream != "Contents/Config-0-ResolvedFeatures":
        return None
    data = SldprtArchive.from_bytes(source).streams[span.stream]
    start, end = span.offset, span.offset + span.length
    if not 0 <= start < end <= len(data):
        return None
    named = [s for s in ParseScalars(data, ParseNames(data))
             if s.name == parameter.name and start < s.name_offset < s.value_offset <= end - 8]
    if len(named) != 1 or named[0].role != "native" or named[0].object_id is None:
        return None
    scalar, = named
    label = re.fullmatch(r"R([0-9]+)(?:\.([0-9]{1,10}))?", parameter.attributes.get("source_text", "").strip())
    if not label or not 0 < scalar.value < 100:
        return None
    old = parameter.attributes.get("native_value") if parameter.attributes.get("native_role") != "unresolved" else None
    if old is not None and scalar.value != old:
        return None
    if old is None:
        shown=parameter.value.value
        observed=step.attributes.get("solidworks.research_fillet_radius")
        if observed is not None:
            if (observed["parameter"]!=parameter.id or observed["fields"]["radius"]["metres"]!=scalar.value
                    or observed["fields"]["radius"]["provenance"]["offset"]!=scalar.value_offset):
                return None
            shown=observed["displayed_mm"]
            if not math.isfinite(shown) or shown!=float(label[0][1:]):
                return None
        if not label[2] or abs(scalar.value * 1000 - shown) > 0.5 * 10 ** -len(label[2]) + 1e-12:
            return None
    needle = struct.pack("<d", scalar.value)
    offsets = []
    pos = data.find(needle, start, end)
    while pos >= 0:
        offsets.append(pos - scalar.value_offset)
        pos = data.find(needle, pos + 8, end)
    if len(offsets) < 3 or offsets[0] != 0:
        return None
    return dict(unit="m", value=scalar.value, offset=scalar.value_offset, stream=span.stream,
                mirror_deltas=offsets[1:])


def RecoverLength(source, step, parameter, policy):
    import re
    import struct
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    if (step.attributes.get("native_type") != "Extrusion" or parameter.value.unit != "mm"
            or parameter.attributes.get("native_role") != "unresolved"
            or parameter.name not in policy or step.provenance is None):
        return None
    span, = [s for s in step.provenance.spans if s.record_kind == "feature-record"]
    if (span.record_kind != "feature-record" or span.stream != "Contents/Config-0-ResolvedFeatures"
            or tuple(parameter.provenance.spans) != (span,)):
        return None
    label = re.fullmatch(r"[0-9]+(?:\.([0-9]{1,10}))?", parameter.attributes.get("source_text", "").strip())
    if not label:
        return None
    data = SldprtArchive.from_bytes(source).streams[span.stream]
    start, end = span.offset, span.offset + span.length
    Require(0 <= start < end <= len(data), "invalid length record")
    scalar, = [s for s in ParseScalars(data, ParseNames(data))
               if s.name == parameter.name and start < s.name_offset < s.value_offset <= end - 8]
    Require(scalar.role == "native" and scalar.object_id is not None and 0 < scalar.value < 100
            and abs(scalar.value * 1000 - parameter.value.value) <= 0.5 * 10 ** -len(label[1] or "00") + 1e-12,
            "inconsistent named length")
    encoded = struct.pack("<d", scalar.value)
    first, second = [m.start() for m in re.compile(re.escape(encoded)).finditer(data, start, end)]
    Require(scalar.value_offset == first and second - first == policy[parameter.name], "length copies changed")
    return dict(unit="m", value=scalar.value, offset=first, mirror_delta=second-first, stream=span.stream)


def Inputs(source, repair=False):
    from convert import open_document
    document = open_document(source, source_format="solidworks.sldprt", strict=True,
                             include_brep=False, include_tessellation=False)
    step, = [f for f in document.feature_timeline if f.name == "RecipeFeature"]
    return OwnerInputs(source, document, step, repair)


def OwnerInputs(source, document, step, repair):
    attrs = step.attributes
    values = {}
    for p in document.parameters:
        if p.owner_id != step.id or p.role.value != "driving" or p.provenance is None:
            continue
        if isinstance(repair, dict):
            recovered = RecoverLength(source, step, p, repair)
            if recovered is not None:
                Require(p.name not in values, "ambiguous repaired dimension")
                values[p.name] = recovered
                continue
        elif repair:
            radius = Radius(source, step, p)
            if radius is not None:
                Require(p.name not in values, "duplicate radius")
                values[p.name] = radius
            continue
        spans = [s for s in p.provenance.spans if s.record_kind == "dimension-scalar" and s.length == 8]
        typed = p.attributes.get("typed_archive_owner")
        if not spans and typed and step.attributes.get("native_type") == "Extrusion":
            record, = p.provenance.spans
            value = p.attributes.get("native_value")
            if (record.record_kind == "typed-archive-object" and typed["class"] == "moLengthParameter_c"
                    and typed["stream"] == record.stream and typed["offset"] == record.offset
                    and typed["end"] == record.offset + record.length and typed["value_field"] == "f58"
                    and p.attributes.get("native_unit") == "m" and p.value.unit == "mm"
                    and type(value) in (float, int) and math.isfinite(value) and value > 0
                    and value == p.attributes.get("native_display_cache_m")
                    and math.isclose(value * 1000, p.value.value, rel_tol=1e-11)):
                Require(p.name not in values, "duplicate typed owner")
                values[p.name] = dict(unit="m", value=value, object_offset=record.offset,
                                      stream=record.stream, field=typed["value_field"])
            continue
        if not spans and p.value.kind.value == "angle":
            value = RefineAngle(source, step, p)
            if value is not None:
                Require(p.name not in values, "duplicate angle owner")
                values[p.name] = value
            continue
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


def Examples(measurements, sources, checkpoint, repair=False, observer=None):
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
        if observer is not None:
            rows.append(dict(file=name, source=saved["sha256"], checkpoint=checkpoint,
                             build=measurements["exact_application_build"], **observer(raw, reopened)))
            continue
        feature, = [f for f in reopened["feature_tree"] if f["name"] == "RecipeFeature"]
        Require(not feature["suppressed"] and not feature["error_code"], "invalid operation")
        operation = feature["operation"]
        truth = {k:v for k,v in operation.items() if k.endswith(("_rad", "_m")) and type(v) in (float,int)}
        result = Inputs(raw, repair)
        Require(result == Inputs(raw, repair), "unstable operation read")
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
