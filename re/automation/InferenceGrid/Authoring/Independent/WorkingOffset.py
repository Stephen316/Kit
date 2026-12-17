# SPDX-License-Identifier: MIT
"""Transfer the typed raw-type-5 start reversal into a strict working read receipt."""

from hashlib import sha256
from math import isclose, isfinite
from pathlib import Path
from struct import error as StructError

from convert.adapters.solidworks.Container.Container import SldprtFormatError
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ReadOffsetOwner import ReadOffsetOwner

STREAM = "Contents/Config-0-ResolvedFeatures"
ERRORS = (ValueError, KeyError, TypeError, OSError, StructError, SldprtFormatError)


def IsOffset(step):
    attributes = step.attributes
    return (attributes.get("native_type") == "Extrusion" and attributes.get("start_condition") == "offset"
            and attributes.get("family_code") == 320 and attributes.get("operation_code") == 0)


def Bind(raw, step):
    attributes = step.attributes
    owner = attributes.get("native_object_id")
    definition = step.definition
    Require(type(owner) is int and owner > 0 and step.id == f"sldprt:feature:{owner}"
            and not step.suppressed and bool(step.name) and attributes.get("schema_code") in (64, 192)
            and attributes.get("termination_code") == 0 and attributes.get("direction_code") in (0, 1)
            and step.provenance is not None and getattr(definition, "second_length", None) is None
            and getattr(definition, "reversed", None) is bool(attributes["direction_code"]), "outside the typed offset boss scope")
    span, = (span for span in step.provenance.spans
             if span.record_kind == "feature-record" and span.stream == STREAM)
    typed = ReadOffsetOwner(raw, step.name, span, owner_id=owner)
    Require(typed is not None, "complete typed rectangle offset owner unavailable")
    reverse = bool(typed["value"])
    distance = typed["parameter_metres"]
    depth = typed["depth_metres"]
    signed = -distance if reverse else distance
    offset_value = getattr(definition, "offset", None)
    length_value = getattr(definition, "length", None)
    Require(isfinite(distance) and distance > 0 and isfinite(depth) and depth > 0
            and offset_value is not None and offset_value.unit == "mm"
            and length_value is not None and length_value.unit == "mm"
            and isclose(offset_value.value, signed * 1000, rel_tol=1e-12, abs_tol=1e-8)
            and isclose(attributes["start_offset_mm"], signed * 1000, rel_tol=1e-12, abs_tol=1e-8)
            and isclose(length_value.value, depth * 1000, rel_tol=1e-12, abs_tol=1e-8),
            "typed start offset differs from the working feature")
    provenance = dict(stream=STREAM, record_class=typed["owner"], field=typed["member"],
                      start_mode=typed["raw_type"], offset=typed["offset"], length=typed["width"],
                      encoding=typed["encoding"], feature_offset=span.offset, feature_length=span.length,
                      start_object=typed["from_object"], display_object=typed["display_object"],
                      parameter_object=typed["parameter_object"], parameter_offset=typed["parameter_offset"])
    return dict(owner_id=owner, owner_name=step.name, offset_reverse=dict(value=reverse, **provenance),
                offset_m=distance, signed_offset_m=signed, depth_m=depth, reverse_direction=definition.reversed)


def Project(document, source, source_sha256):
    """Return source-bound per-owner observations from the existing strict reader process."""
    if document.source.format_id != "solidworks.sldprt":
        return []
    candidates = [step for step in document.feature_timeline if IsOffset(step)]
    if not candidates:
        return []
    base = dict(status="held", source=source_sha256, registry_admission=False, native_acceptance="not_established")
    try:
        path = Path(source).absolute()
        raw = ReadBytes(path)
        Require(document.source.sha256 == source_sha256 == sha256(raw).hexdigest(), "working offset source pin changed")
        rows = []
        for step in candidates:
            result = dict(base, owner=step.id, owner_id=step.attributes.get("native_object_id"))
            try:
                fields = Bind(raw, step)
            except ERRORS as error:
                rows.append(dict(result, reason=str(error)[:240]))
            else:
                rows.append(dict(result, status="provisional_offset_switch", fields=fields))
        Require(ReadBytes(path) == raw, "working offset source changed during projection")
        return rows
    except ERRORS as error:
        return [dict(base, owner=step.id, owner_id=step.attributes.get("native_object_id"), reason=str(error)[:240])
                for step in candidates]
