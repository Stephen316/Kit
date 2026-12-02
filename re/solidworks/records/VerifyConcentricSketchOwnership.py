import argparse
from hashlib import sha256
import json
from math import isclose, pi
from pathlib import Path
import subprocess
import sys

from convert import open_document
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry, PointGeometry

CASES = {
    "Discovery": {
        "witness": "06745aa20f6410e8ef421f41dbd7a810b3787ddefa970c34ea3db3162a7fdafa",
        "baseline.SLDPRT": "5493e2761ff262bc93d744eecd9d7a6f857d2549ec3e59b961649cea8105bacd",
        "final-restored.SLDPRT": "8e150f67edcbe5b0c8253d8aab38f191f29f92e44aa77db027a6743e485460ab",
        "reopen": "944f6d0a12df6aaaa13e29e659a7ac58d32e8369e52c6fb33cfd14338fb8fc19",
        "centre": (0.0, 0.0),
        "outer": 1,
        "inner": 2,
    },
    "Holdout": {
        "witness": "fde945d33135f8b2f811d6fcb006b241b1468ca6b515768933bfe0b5a6681801",
        "baseline.SLDPRT": "e2354eb3afd9f999148d3310e777140e2345efa9a319f5964f6fc89d59396eee",
        "final-restored.SLDPRT": "2542ac31400d8441535e62b4364d79cfc12cea5466a2992410a05b3270b6e3e0",
        "reopen": "e959dea6e3247aea2e1a44922ebe19cd775c70f781af82b1543a936e72493668",
        "centre": (4.125, -2.75),
        "outer": 2,
        "inner": 1,
    },
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"source custody mismatch for {path.name}")
    return raw


def match(actual, expected):
    return isclose(actual, expected, rel_tol=0.0, abs_tol=1e-8)


def native_targets(case_root, case):
    witness = json.loads(pinned(case_root / "VerifiedNativeWitness.json", case["witness"]))
    receipt = json.loads(pinned(case_root / "Capture/concentric-reopen.json", case["reopen"]))
    for name in ("baseline.SLDPRT", "final-restored.SLDPRT"):
        require(witness["archives"][name]["sha256"] == case[name], f"witness archive mismatch for {name}")
    reopened = receipt["reopened"]["final-restored.SLDPRT"]["as_opened"]
    sketches = reopened["sketches"]
    if isinstance(sketches, dict):
        sketches = sketches.values()
    (sketch,) = (value for value in sketches if value["name"] == "ConcentricProfile")
    require(sketch["region_count"] == 2, "native reopen did not expose both selectable sketch regions")
    require(match(sketch["section_area_mm2"], pi * (8.75**2 - 3.25**2)),
            "native sketch section differs from the annular area")
    for role, radius in (("outer", 8.75), ("inner", 3.25)):
        member = case[role]
        (entity,) = (row for row in sketch["entities"] if row["id"] == [member - 1, member])
        (driver,) = (row for row in reopened["display_bindings"] if row["role"] == f"{role}_radius_mm")
        require(not entity["construction"] and match(entity["radius_mm"], radius), f"native {role} member differs")
        require(driver["driven_state"] == 2 and driver["attached_segment_ids"] == [entity["id"]], f"native {role} attachment differs")
    require("ConcentricProfile" in reopened["boss_parents"], "native Boss lost its profile parent")


def projection(document, case, expected, expect_boss=False):
    (sketch,) = document.sketches
    circles = {entity.attributes["object_index"]: entity for entity in sketch.entities
               if isinstance(entity.geometry, CircleGeometry)}
    params = {value.name: value for value in document.parameters}
    require(set(circles) == {case["inner"], case["outer"]}, "public circle member roster differs")
    for member in circles.values():
        require(match(member.geometry.center.x, case["centre"][0])
                and match(member.geometry.center.y, case["centre"][1]), "public circle centre differs")
        require(member.construction is (not expected), "public circle construction state differs")
    roles = {}
    for role, radius in (("outer", 8.75), ("inner", 3.25)):
        parameter = params[f"{role}_radius_mm"]
        (rule,) = (value for value in sketch.constraints if value.parameter_id == parameter.id)
        target = circles[case[role]]
        require(match(parameter.value.value, radius) and match(target.geometry.radius, radius),
                f"public {role} radius differs")
        refs = tuple(reference.entity_id for reference in rule.references)
        require((rule.kind, refs) == (("radius", (target.id,)) if expected else ("distance", ())),
                f"public {role} radius binding differs")
        roles[role] = {"member": case[role], "references": len(refs)}
    require(match(params["depth_mm"].value.value, 16.5), "public blind depth differs")
    if expected and expect_boss:
        (boss,) = (step for step in document.feature_timeline if step.kind == "extrusion")
        require(boss.operation == "create" and boss.attributes["operation_code"] == 0,
                "the lone saved operation must create the first body")
        require(boss.attributes["solidworks.native_merge_request"] is False
                and boss.attributes["solidworks.configured_output_atom_id"] == 101,
                "the saved boss merge request or configured output atom differs")
        owner = boss.attributes["solidworks.native_merge_request_owner"]
        require(owner["class"] == "moEndSpec_c" and owner["field"] == "f128"
                and owner["end"] > owner["offset"],
                "the raw request is missing its typed declaration")

    loops = [tuple(item) for item in sketch.closed_profile_entity_ids]
    required = [(circles[case["inner"]].id,), (circles[case["outer"]].id,)] if expected else []
    require(loops == required, "public ordered nested chains differ")
    result = {"radial_bindings": roles, "closed_profiles": len(loops)}
    if expected and expect_boss:
        result["boss"] = {"operation": boss.operation.value, "raw_operation_code": boss.attributes["operation_code"],
                          "merge_requested": boss.attributes["solidworks.native_merge_request"],
                          "atom": boss.attributes["solidworks.configured_output_atom_id"]}
    return result


def cli_decode(source):
    result = subprocess.run(
        [sys.executable, "-B", "-m", "convert", "decode", str(source), "--from", "solidworks.sldprt"],
        capture_output=True, check=True, timeout=60,
    )
    wire = json.loads(result.stdout)
    require(wire["partial"] is False, "CLI returned a partial decode")
    return CadDocument.from_json(json.dumps(wire["document"]))


def centre_projection(document, case, label):
    (sketch,) = document.sketches
    entities = {item.id: item for item in sketch.entities}
    fixed = label == "Holdout"
    (relation,) = (item for item in sketch.constraints if item.kind != "radius")
    require(relation.kind == ("fixed" if fixed else "coincident"), "centre relation kind differs")
    require(relation.parameter_id is None and not relation.suppressed, "centre relation is not live logical intent")
    operands = [entities[reference.entity_id] for reference in relation.references]
    require(len(operands) == (1 if fixed else 2), "centre relation operand count differs")
    centre = operands[-1]
    for point in operands:
        require(isinstance(point.geometry, PointGeometry), "centre relation lost its actual point")
        require((point.geometry.point.x, point.geometry.point.y) == case["centre"], "centre point coordinates differ")
        require(point.construction, "centre helper was promoted to profile geometry")
    require(centre.attributes["native_point_id"] == (0, 2) and centre.fixed is fixed, "shared centre identity differs")
    require(len(relation.provenance.spans) == len(operands), "centre relation lacks complete typed operand provenance")
    require(all(item.attributes["solidworks.center_sketch_entity_id"] == centre.id
                for item in sketch.entities if isinstance(item.geometry, CircleGeometry)),
            "both actual rings must name the same centre")
    if not fixed:
        peer = operands[0]
        require(peer.id != centre.id and peer.fixed and peer.attributes["native_point_id"] == (3, 4)
                and peer.attributes["native_origin_feature_id"] == 5
                and peer.attributes["native_origin_point_slot"] == 0
                and peer.attributes["native_origin_ghost_id"] == 10001, "coincidence lost its actual Origin owner")
    return {"relation": relation.kind, "operands": [list(point.attributes["native_point_id"]) for point in operands]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-root", type=Path, required=True)
    parser.add_argument("--expect", choices=("scope-missing", "profile-and-radial"), required=True)
    parser.add_argument("--expect-centre", action="store_true")
    parser.add_argument("--expect-body", action="store_true")
    parser.add_argument("--expect-boss", action="store_true")
    args = parser.parse_args()
    expected = args.expect == "profile-and-radial"
    result = {}
    for label, case in CASES.items():
        case_root = args.native_root / f"Concentric{label}Dd53f8a7Checked"
        native_targets(case_root, case)
        phases = {}
        for name in ("baseline.SLDPRT", "final-restored.SLDPRT"):
            archive = case_root / "Capture" / name
            data = pinned(archive, case[name])
            reads = {
                "sdk_full": open_document(data, source_format="solidworks.sldprt", strict=True),
                "sdk_design": open_document(data, source_format="solidworks.sldprt", strict=True, include_brep=False),
                "cli": cli_decode(archive),
            }
            if args.expect_centre:
                reads["sdk_json"] = CadDocument.from_json(reads["sdk_design"].to_json())
            phases[name] = {method: projection(value, case, expected, args.expect_boss) for method, value in reads.items()}
            if args.expect_centre:
                for method, value in reads.items():
                    phases[name][method]["centre"] = centre_projection(value, case, label)
            if args.expect_body:
                for method, value in reads.items():
                    phases[name].setdefault(method, {})["body"] = body_projection(value)
        result[label] = phases
    print(json.dumps({"expect": args.expect, "cases": result}, sort_keys=True))


def body_projection(document):
    (config,) = document.configurations
    (body,) = document.bodies
    require(config.name == "Default" and config.active, "configuration differs")
    require(body.name == "ConcentricBoss" and body.final_feature_id == "sldprt:feature:34",
            "body folder lost the proven solid name or feature")
    require(body.attributes["native_body_atom_id"] == 101
            and body.attributes["solidworks.body_visible"] is True, "body folder ownership differs")
    require(body.provenance.native_id == "101", "body provenance does not identify its atom")
    spans = [(span.stream, span.record_kind, span.offset, span.length) for span in body.provenance.spans]
    require(spans == [
        ("SwDocContentMgr/SwDocContentMgrInfo", "body-folder-name", 287, 36),
        ("SwDocContentMgr/SwDocContentMgrInfo", "body-folder-visibility", 353, 8),
    ], "body folder spans differ")
    return {"atom": 101, "name": body.name, "visible": True}


if __name__ == "__main__":
    main()
