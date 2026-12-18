# SPDX-License-Identifier: MIT
"""Project the independently qualified fillet switch onto strict working sources."""

import json
from math import isfinite
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from OperationFields import Require
from Records import digest
from TangentFixtureDispatch import Canonical
from WorkingOffsetChallenge import ERRORS, ReadTracked
from WorkingOffsetQualification import DiscoveryFields
from WorkingQualifiedOffset import PinHoldouts, ProjectVerified, ReRead, ReplayPass, Targets
from WorkingTangentComparison import ARTIFACT as COMPARISON, Discovery, Sha
from WorkingTangentQualification import (
    ARTIFACT as QUALIFICATION, PLAN_PIN, TYPED_OWNER, VARIANTS, Attach as Qualify, HoldoutRequest, STREAM,
)
from WorkingTangentValidationDispatch import ALLOWANCE, Attach as VerifyOwner


ARTIFACT = "QualifiedTangentProjections.json"


def VerifyPass(learning, tangent_comparison, supplied, reader, run, save, digest_file, pins):
    proof, comparison, path, pin = ReplayPass(
        learning, tangent_comparison, supplied, run, save, digest_file, pins, owner="tangent_validation_owner",
        marker=ALLOWANCE, qualification=QUALIFICATION, comparison_name=COMPARISON, label="tangent",
        verify_owner=VerifyOwner, qualify=Qualify,
    )
    scope = proof["scope"]
    Require(proof["status"] == "qualified_typed_switch" and proof["role"] == "independent_validation"
            and proof["registry_admission"] is False and proof["publication"] is False
            and proof["native_acceptance"] == "not_established"
            and len(proof["reports"]) == len(set(proof["reports"])) == len(VARIANTS) and all(map(Sha, proof["reports"]))
            and scope["reader"] == reader and scope["build"] == learning["build"] and scope["owner"] == TYPED_OWNER
            and scope["discovery"] == digest(DiscoveryFields(comparison)) and scope["reports"] == comparison["reports"],
            "tangent qualification does not match the working reader or sealed discovery")
    PinHoldouts(learning, proof, pins, owner="radius_owner", marker_name=PLAN_PIN, holdout=HoldoutRequest,
                count=len(VARIANTS), label="tangent")
    candidate = learning["tangent_candidates"]
    Require(comparison["freeze"]["candidates"] == candidate["sha256"], "tangent qualification candidate pin changed")
    config = Canonical(learning["radius_owner"]["config"])
    state = ReadTracked(config.parent / "Status.json", pins, scope["snapshot"])
    record = ReadTracked(Canonical(candidate["path"]), pins, candidate["sha256"])
    _, history, _, _, _, _ = Discovery(record, state)
    survivor = candidate.get("survivors")
    Require(comparison["freeze"]["survivors"] == (survivor["sha256"] if survivor else None),
            "tangent qualification historical survivor pin changed")
    if survivor:
        historical = ReadTracked(Canonical(survivor["path"]), pins, survivor["sha256"])
        history.update("archive:" + token for token in historical["comparison"]["sources"])
    exposed = history | set(comparison["evidence_tokens"]) | set(proof["evidence_tokens"])
    return dict(path=str(path), sha256=pin, scope=scope, reports=proof["reports"]), exposed


def TangentRows(document, source, pin, observations):
    from FilletTangentPropagation import Project

    available = {step.attributes.get("native_object_id") for step in document.feature_timeline
                 if step.attributes.get("native_type") == "Fillet"}
    return [Project(source, pin, owner) for owner in sorted({switch["owner_id"] for switch in observations} & available)]


def BindTangent(saved, document, switch):
    from interchange.history import FilletFeature

    owner_id = switch["owner_id"]
    owner = f"sldprt:feature:{owner_id}"
    typed = switch["fields"]
    flag = typed["tangent_propagation"]
    step, = [item for item in document.feature_timeline if item.id == owner]
    attrs = step.attributes
    radius = getattr(step.definition, "radius", None)
    selected = attrs["selected_local_ids"]
    references = attrs["native_selection_references"]
    Require(type(owner_id) is int and owner_id > 0 and attrs.get("native_object_id") == typed["owner_id"] == owner_id
            and step.name == typed["owner_name"] and not step.suppressed
            and attrs["native_type"] == "Fillet" and attrs["family_code"] == attrs["operation_code"] == 0
            and attrs["schema_code"] == 64 and attrs["selection_kind"] == "edge"
            and len(selected) == len(references) == 1 and len(references[0]) == 2 and references[0][1] == selected[0]
            and isinstance(step.definition, FilletFeature) and not step.definition.variable_radius_parameter_ids
            and radius.unit == "mm" and isfinite(radius.value) and radius.value > 0 and radius.value == attrs["radius_mm"],
            "working tangent switch lies outside the qualified single-edge constant-radius fillet scope")
    native_offset = flag["owner_offset"] + 6 + len(TYPED_OWNER["class_name"])
    native_end = flag["owner_end"]
    span, = [item for item in step.provenance.spans if item.stream == STREAM and item.record_kind == "feature-record"]
    Require(all(flag[key] == expected for key, expected in TYPED_OWNER.items()) and type(flag["value"]) is bool
            and span.offset == native_offset and span.offset + span.length == native_end
            and native_offset < flag["radial_offset"] < flag["radial_end"] <= flag["preceding_list_offset"]
            < flag["offset"] < native_end, "working tangent switch lacks the qualified typed member and feature interval")

    saved_owner, = [item for item in saved["feature_timeline"]["$tuple"] if item["id"] == owner]
    saved_span, = [item for item in saved_owner["provenance"]["spans"]["$tuple"] if item["stream"] == STREAM
                   and item["record_kind"] == "feature-record"]
    old = saved_owner["attributes"]
    definition = saved_owner["definition"]
    Require(saved_owner["name"] == step.name and saved_owner["suppressed"] is False
            and all(old[key] == attrs[key] for key in ("native_object_id", "native_type", "family_code", "operation_code",
                                                       "schema_code", "selection_kind", "radius_mm"))
            and old["selected_local_ids"]["$tuple"] == list(selected)
            and old["native_selection_references"]["$tuple"] == [{"$tuple": list(references[0])}]
            and definition["$type"] == "FilletFeature" and not definition["variable_radius_parameter_ids"]["$tuple"]
            and definition["radius"]["unit"] == radius.unit and definition["radius"]["value"] == radius.value
            and saved_span["offset"] == native_offset and saved_span["offset"] + saved_span["length"] == native_end,
            "saved working document does not identify the same typed tangent fillet")
    return dict(selected_edge_id=selected[0])


def Attach(learning, tangent_comparison, tangent_qualification, documents, reader, run, save, digest_file):
    """Attach qualified saved-switch observations without changing the existing working reads."""
    base = dict(status="held", registry_admission=False, native_acceptance="not_established")
    try:
        targets = Targets(documents, run, switch_key="tangent_switches", status="provisional_tangent_propagation", label="tangent")
        if not targets:
            return None
        pins = {}
        proof, excluded = VerifyPass(learning, tangent_comparison, tangent_qualification, reader, run, save, digest_file, pins)
        return ProjectVerified(reader, targets, run, save, digest_file, proof, excluded, pins,
                               script=Path(__file__).resolve(), artifact=ARTIFACT, label="tangent")
    except ERRORS as error:
        return dict(base, reason=str(error)[:350])


if __name__ == "__main__":
    print(json.dumps(ReRead(*json.load(sys.stdin), project=TangentRows, bind=BindTangent, label="tangent"), allow_nan=False))
