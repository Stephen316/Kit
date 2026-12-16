# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import math
import re
import struct

from OperationFields import Require
from Records import digest


def Extract(raw):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    document = open_document(raw, source_format="solidworks.sldprt", strict=True,
                             include_brep=False, include_tessellation=False)
    stream = "Contents/Config-0-ResolvedFeatures"
    data = SldprtArchive.from_bytes(raw).streams[stream]
    scalars = list(ParseScalars(data, ParseNames(data)))
    fields = {}
    for p in document.parameters:
        if p.role.value != "driving" or not p.name.endswith("_mm"):
            continue
        owner, = [f for f in document.feature_timeline if f.id == p.owner_id]
        key = p.name + "@" + owner.name
        span, = p.provenance.spans
        value = p.attributes.get("native_value")
        role = p.attributes.get("native_role")
        fallback = span.record_kind == "feature-record" and role == "unresolved" and span.stream == stream
        if fallback:
            record, = [s for s in owner.provenance.spans if s.record_kind == "feature-record" and s.stream == stream]
            Require(span == record and 0 <= span.offset < span.offset+span.length <= len(data), "wrong record")
            s, = [s for s in scalars if s.name == p.name
                  and span.offset < s.name_offset < s.value_offset <= span.offset+span.length-8]
            label = re.fullmatch(r"[0-9]+(?:\.([0-9]{1,10}))?", p.attributes.get("source_text","").strip())
            Require(label and s.object_id is not None and s.role == "native" and p.value.unit == "mm"
                    and abs(s.value*1000 - p.value.value) <= .5*10**-len(label[1] or "00")+1e-12,
                    "inconsistent display control")
            value = s.value
        offset = s.value_offset if fallback else span.offset
        Require(key not in fields and span.stream in (stream, 'Contents/Config-0') and p.attributes.get("native_unit") == "m"
                and type(value) in (float,int) and math.isfinite(value) and value > 0
                and role in ("native", "driving", "unresolved")
                and (fallback or span.record_kind in ("dimension-scalar", "sketch-diameter-scalar") and span.length == 8),
                "unsupported dimension source")
        item = dict(value=value, offset=offset, unresolved=role == "unresolved", kind=span.record_kind, recovered_from_record=fallback)
        fields[key] = item
        if not fallback and (span.record_kind != "dimension-scalar" or span.stream != stream):
            Require(role != "unresolved", "unresolved sketch owner")
            continue
        records = [s for s in owner.provenance.spans if s.record_kind == "feature-record" and s.stream == stream
                   and 0 <= s.offset < offset <= s.offset+s.length-8 <= len(data)-8]
        if len(records) != 1 and role != "unresolved":
            continue
        record, = records
        start, end = record.offset, record.offset+record.length
        named = [s for s in scalars if s.name == p.name and start < s.name_offset < s.value_offset <= end-8]
        if len(named) != 1 and role != "unresolved":
            continue
        s, = named
        if (s.role != "native" or s.object_id is None or s.value_offset != offset or s.value != value):
            Require(role != "unresolved", "conflicting scalar ownership")
            continue
        needle = struct.pack("<d", value)
        copies = [m.start()-s.value_offset for m in re.compile(re.escape(needle)).finditer(data, s.value_offset, end)]
        shape = {k:owner.attributes.get(k) for k in ("native_type","family_code","operation_code","termination_code")}
        item.update(shape=shape, copies=copies, stream=stream)
    Require(fields, "no named lengths")
    return fields


def Observe(raw, reopened):
    fields = Extract(raw)
    Require(fields == Extract(raw), "unstable scalar extraction")
    for key,item in fields.items():
        name, owner = key.split("@")
        f, = [f for f in reopened["feature_tree"] if f["name"] == owner]
        d, = [d for d in f["dimensions"] if d["name"] == name]
        Require(not f["suppressed"] and not f["warning"] and not f["error_code"]
                and d["full_name"].startswith(key + "@") and math.isclose(d["system_value"],item["value"],
                rel_tol=1e-11, abs_tol=1e-13), "native dimension mismatch")
        item["matches"] = sorted(k for k,v in (f["operation"] or {}).items() if k.endswith("_m")
                                 and type(v) in (int,float) and math.isclose(v,item["value"],rel_tol=1e-11,abs_tol=1e-13))
        item["native_type"] = f["type"]
    return dict(fields=fields)


def Compile(samples):
    build, = {s["build"] for s in samples}
    required = sorted({k for s in samples for k,v in s["fields"].items() if v["unresolved"]})
    Require(required, "no unresolved dimension")
    code = {}
    for key in required:
        rows = [s["fields"][key] for s in samples if key in s["fields"]]
        Require(len(rows) >= 3 and len({r["value"] for r in rows}) >= 2, "missing independent edit")
        owners = {digest(r["shape"]) for r in rows}
        Require(len(owners) == 1 and len({r["native_type"] for r in rows}) == 1, "ambiguous shape")
        matches = set.intersection(*(set(r["matches"]) for r in rows))
        Require(len(matches) == 1, "no unique operation binding")
        checks = sorted(set.intersection(*(set(r["copies"]) for r in rows)))
        Require(len(checks) >= 2 and checks[0] == 0, "missing stable mirrored field")
        code[key] = dict(shape=rows[0]["shape"], copies=checks, operation=matches.pop(),
                         native_type=rows[0]["native_type"], stream=rows[0]["stream"])
    return dict(build=build, code=code, encoding="named-f64le-metres-v1")


def Apply(rule, fields, build, measured=False):
    Require(rule["encoding"] == "named-f64le-metres-v1" and rule["build"] == build, "wrong application build")
    result = {}
    for key, item in fields.items():
        if key not in rule["code"]:
            Require(not item["unresolved"], "uncovered unresolved dimension")
            continue
        step = rule["code"][key]
        Require(step["shape"] == item.get("shape") and step["stream"] == item.get("stream")
                and len(step["copies"]) >= 2 and set(step["copies"]) <= set(item["copies"]),
                "compiled ownership check failed")
        if measured:
            Require(step["operation"] in item["matches"] and step["native_type"] == item["native_type"],
                    "independent operation mismatch")
        result[key] = dict(value=item["value"], unit="m", field=step["operation"], offset=item["offset"])
    return result
