import argparse
import hashlib
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

from SemanticComparison import (
    DOCUMENT_BYTES,
    bounded_json,
    compare_documents,
    pinned_bytes,
)
from SemanticGraph import pointer

from interchange.Features.FeatureBody import DesignBody
from interchange.document.Models.DocumentModel import CadDocument
from interchange.materials.MaterialRecord import MaterialRecord
from interchange.serialization.JsonCodec import LoadJson

MATERIAL = ("materials", "$tuple", 0, "id")
BODY_MATERIAL = ("bodies", "$tuple", 0, "material_id")
ARCHIVE = ("source", "sha256")
ZERO = dict.fromkeys(
    ("length_mm", "angle_rad", "dimensionless", "area_mm2", "volume_mm3"), 0
)


def read_document(path, seal):
    data = pinned_bytes(path, seal, DOCUMENT_BYTES)
    wire = bounded_json(data)
    document = LoadJson(data.decode("utf-8"))
    if not isinstance(document, CadDocument) or not isinstance(wire, dict):
        raise ValueError("material proof requires typed CadDocument inputs")
    document.assert_valid()
    return wire, document


def wire_differences(first, second, path=()):
    if type(first) is not type(second):
        yield path, "changed_type"
    elif isinstance(first, dict):
        for key in sorted(first.keys() | second.keys()):
            if key not in first or key not in second:
                yield (*path, key), "missing_field"
            else:
                yield from wire_differences(first[key], second[key], (*path, key))
    elif isinstance(first, list):
        if len(first) != len(second):
            yield path, "changed_length"
        for index, (left, right) in enumerate(zip(first, second)):
            yield from wire_differences(left, right, (*path, index))
    elif isinstance(first, float):
        if first.hex() != second.hex():
            yield path, "changed_value"
    elif first != second:
        yield path, "changed_value"


def identity_occurrences(wire, declared_ids, path=()):
    if isinstance(wire, dict):
        for key, value in wire.items():
            if any(identity in key for identity in declared_ids):
                yield (*path, key), "key", key
            yield from identity_occurrences(value, declared_ids, (*path, key))
    elif isinstance(wire, list):
        for index, value in enumerate(wire):
            yield from identity_occurrences(value, declared_ids, (*path, index))
    elif isinstance(wire, str) and any(identity in wire for identity in declared_ids):
        yield path, "value", wire


def body_material(wire, document, identity, declared_ids):
    if (
        document.source.format_id != "fusion.f3d"
        or document.units != "mm"
        or len(document.materials) != 1
        or len(document.bodies) != 1
        or document.assembly is not None
    ):
        raise ValueError(
            "material proof requires one Fusion part body and one material"
        )
    (material,), (body,) = document.materials, document.bodies
    if type(material) is not MaterialRecord or type(body) is not DesignBody:
        raise ValueError("material proof requires typed body and material records")
    if material.id != identity or body.material_id != identity:
        raise ValueError(
            "material identity does not uniquely resolve from its owning body"
        )
    (material_wire,) = wire["materials"]["$tuple"]
    (body_wire,) = wire["bodies"]["$tuple"]
    if (
        set(material_wire) != {"$type", "id", "name", "density", "color_value"}
        or material_wire["$type"] != "MaterialRecord"
        or body_wire["$type"] != "Body"
        or type(material.Density) not in (int, float)
        or material.Density <= 0
        or not isinstance(material.ColorValue, tuple)
        or len(material.ColorValue) != 4
        or any(
            type(channel) not in (int, float) or not 0 <= channel <= 1
            for channel in material.ColorValue
        )
    ):
        raise ValueError("unsupported typed material payload or layout")
    expected = {
        (MATERIAL, "value", identity),
        (BODY_MATERIAL, "value", identity),
    }
    for occurrence in identity_occurrences(wire, declared_ids):
        if occurrence not in expected:
            raise ValueError(
                "material identity has additional references or collisions"
            )
        expected.remove(occurrence)
    if expected:
        raise ValueError("material identity has additional references or collisions")
    return body, material


def native_body(observation, body, material):
    bodies = observation.get("bodies") if isinstance(observation, dict) else None
    if (
        not isinstance(bodies, list)
        or len(bodies) != 1
        or not isinstance(bodies[0], dict)
    ):
        raise ValueError("native observation does not identify a unique body")
    observed = bodies[0]
    material_ref, appearance = observed.get("material"), observed.get("appearance")
    for record in (material_ref, appearance):
        if (
            not isinstance(record, dict)
            or set(record) != {"id", "name"}
            or any(not isinstance(value, str) or not value for value in record.values())
        ):
            raise ValueError("native observation lacks material or appearance identity")
    density, rgba = observed.get("density_kg_per_cm3"), observed.get("appearance_rgba")
    if (
        observed.get("solid") is not True
        or observed.get("name") != body.name
        or material_ref["name"] != material.name
        or type(density) not in (int, float)
        or Fraction(str(density)) * 1_000_000 != Fraction(str(material.Density))
        or not isinstance(rgba, list)
        or len(rgba) != 4
        or any(type(channel) is not int or not 0 <= channel <= 255 for channel in rgba)
        or any(
            (channel / 255).hex() != float(value).hex()
            for channel, value in zip(rgba, material.ColorValue)
        )
    ):
        raise ValueError(
            "effective measured body material, density or appearance disagrees"
        )
    return {
        "material": material_ref,
        "appearance": appearance,
        "density_kg_per_cm3": density,
        "rgba": rgba,
    }


def stages(first, second, documents, bindings):
    left, right = documents
    original, restored = first.get("stage"), second.get("stage")
    build, case = first.get("application_build"), first.get("case")
    if (
        not isinstance(original, str)
        or not original.endswith("Candidate")
        or restored != original.removesuffix("Candidate") + "ReopenRestored"
        or any(not isinstance(value, str) or not value for value in (build, case))
        or build != second.get("application_build")
        or case != second.get("case")
        or first.get("status") != "passed"
        or second.get("status") != "passed"
        or any(
            re.fullmatch("[0-9a-f]{64}", item.source.sha256) is None
            for item in documents
        )
        or type(first.get("pid")) is not int
        or type(second.get("pid")) is not int
        or min(first["pid"], second["pid"]) <= 0
        or first["pid"] == second["pid"]
        or first.get("input_sha256") != left.source.sha256
        or second.get("input_sha256") != right.source.sha256
        or first["archives"]["Restored.f3d"] != right.source.sha256
    ):
        raise ValueError(
            "native stage does not bind the exact candidate and independent restored reopen"
        )
    rows = [
        native_body(record["observations"][phase], *binding)
        for record, binding, phases in (
            (first, bindings[0], ("opened", "rebuilt", "restored")),
            (second, bindings[1], ("opened", "rebuilt")),
        )
        for phase in phases
    ]
    if any(row != rows[0] for row in rows[1:]):
        raise ValueError(
            "measured effective material or appearance changed between stages"
        )
    return {
        "application_build": build,
        "candidate_stage": original,
        "reopen_stage": restored,
        "observations": len(rows),
        **rows[0],
    }


def compare(arguments):
    wires, documents = zip(
        *(
            read_document(
                getattr(arguments, side), getattr(arguments, side + "_sha256")
            )
            for side in ("first", "second")
        )
    )
    raw = compare_documents(*documents, ZERO, "mm", "mm", 20000)
    iterator = wire_differences(*wires)
    differences = []
    for difference in iterator:
        differences.append(difference)
        if len(differences) == 65:
            break
    report = {
        "scope": "single_local_fusion_material_bijection",
        "status": "refused",
        "exact_graph_equal": not any(path != ARCHIVE for path, _ in differences),
        "exact_input_fields_equal": not differences,
        "semantic_qualification": "unverified",
        "native_acceptance": "not_established",
        "input_sha256": {
            name: getattr(arguments, name + "_sha256")
            for name in ("first", "second", "candidate_stage", "reopen_stage")
        },
        "archive_sha256": {
            name: document.source.sha256
            for name, document in zip(("first", "second"), documents)
        },
        "typed_differences": [
            {"path": "/" + "/".join(map(pointer, path)), "reason": why}
            for path, why in differences[:64]
        ],
        "typed_differences_truncated": len(differences) > 64,
        "raw_semantic_comparison": raw,
    }
    first_id, second_id = arguments.first_material_id, arguments.second_material_id
    report["declared_material_pair"] = {"first": first_id, "second": second_id}
    try:
        if (
            not first_id
            or not second_id
            or first_id == second_id
            or max(len(first_id), len(second_id)) > 512
        ):
            raise ValueError("declare two distinct exact material identities")
        if (
            len(differences) != 3
            or set(differences)
            != {(path, "changed_value") for path in (ARCHIVE, MATERIAL, BODY_MATERIAL)}
            or raw["comparison"]["search_limited"]
            or raw["comparison"]["ambiguous"]
        ):
            raise ValueError(
                "field changes exceed the single local mapping and archive digest"
            )
        bindings = tuple(
            body_material(wire, doc, identity, (first_id, second_id))
            for wire, doc, identity in zip(wires, documents, (first_id, second_id))
        )
        measurements = [
            bounded_json(
                pinned_bytes(
                    getattr(arguments, name),
                    getattr(arguments, name + "_sha256"),
                    DOCUMENT_BYTES,
                )
            )
            for name in ("candidate_stage", "reopen_stage")
        ]
        if not all(isinstance(item, dict) for item in measurements):
            raise ValueError("native material stage must be a JSON object")
        native = stages(*measurements, documents, bindings)
    except KeyError:
        report["reason"] = (
            "required typed material, body or native stage fields are absent"
        )
    except (TypeError, ValueError, OSError) as exc:
        report["reason"] = str(exc)
    else:
        report["status"] = "observed_local_bijection"
        report["binding"] = {
            "body_id": bindings[0][0].id,
            "first_material_id": first_id,
            "second_material_id": second_id,
        }
        report["measured_appearance_and_density"] = native
    return report


def main():
    parser = argparse.ArgumentParser(
        description="Verify a sealed, single-body Fusion material identity mapping offline"
    )
    for name in ("first", "second", "candidate-stage", "reopen-stage"):
        parser.add_argument("--" + name, type=Path, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    for side in ("first", "second"):
        parser.add_argument("--" + side + "-material-id", required=True)
    try:
        report = compare(parser.parse_args())
        report["proof_script_sha256"] = hashlib.sha256(
            Path(__file__).read_bytes()
        ).hexdigest()
        payload = json.dumps(
            report, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        if len(payload.encode("utf-8")) > DOCUMENT_BYTES:
            raise ValueError("material proof report exceeds 32 MiB")
        print(payload)
        return 0 if report["status"] == "observed_local_bijection" else 2
    except (
        OSError,
        ValueError,
        TypeError,
        RecursionError,
        ArithmeticError,
        LookupError,
    ) as exc:
        print(f"material proof refused: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
