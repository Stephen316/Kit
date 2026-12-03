import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path


def digest(bytes_value):
    return hashlib.sha256(bytes_value).hexdigest()


def vector(record):
    return tuple(record[axis] for axis in "xyz")


def near(actual, expected):
    return len(actual) == len(expected) and all(
        math.isclose(a, e, rel_tol=1e-9, abs_tol=1e-8)
        for a, e in zip(actual, expected, strict=True)
    )


def compare_document(document, case, observation):
    parameters = {param["id"]: param for param in document["parameters"]["$tuple"]}
    sketch_feature, feature = document["feature_timeline"]["$tuple"]
    definition = feature["definition"]
    plane, = document["support_planes"]["$tuple"]
    sketch, = document["sketches"]["$tuple"]
    circle, = [item for item in sketch["entities"]["$tuple"] if item["geometry"]["$type"] == "CircleGeometry"]
    topology, = [body["topology"] for body in document["bodies"]["$tuple"]]
    body, = document["bodies"]["$tuple"]
    material, = document["materials"]["$tuple"]
    sdk_basis = plane["transform"]
    api_basis = observation["profile"]["transform"]
    roles = {
        "along_parameter_id": ("AlongDistance", "first", 10),
        "against_parameter_id": ("AgainstDistance", "second", 10),
        "start_offset_id": ("ProfileOffset", "offset", 10),
        "taper_parameter_id": ("TaperAngle", "draft_first", 1),
        "second_taper_id": ("Side2TaperAngle", "draft_second", 1),
    }
    checks = {
        key: (
            parameters[definition[key]]["attributes"]["native_name"] == native_role
            and near((parameters[definition[key]]["value"]["value"],), (observation[measurement] * scale,))
        )
        for key, (native_role, measurement, scale) in roles.items()
    }
    checks["drivers"] = (
        len(parameters) == 5
        and set(parameters) == set(feature["parameter_ids"]["$tuple"])
        and all(value["owner_id"] == feature["id"] for value in parameters.values())
        and len({definition[role] for role in roles}) == 5
    )
    checks["placement"] = plane["name"] == case["spec"]["basis"] and all(
        near(vector(sdk_basis[name]), expected)
        for name, expected in {
            "origin": tuple(api_basis[i] * 10 for i in (3, 7, 11)),
            "x_axis": tuple(api_basis[i] for i in (0, 4, 8)),
            "y_axis": tuple(api_basis[i] for i in (1, 5, 9)),
            "z_axis": tuple(api_basis[i] for i in (2, 6, 10)),
        }.items()
    )
    checks["feature"] = (
        definition["$type"] == "DistanceExtrude"
        and definition["side_mode"] == "two_sided"
        and vector(definition["direction"]) == vector(sdk_basis["z_axis"])
        and feature["operation"]["value"] == "create"
        and [sketch_feature["name"], feature["name"]] == [value["name"] for value in observation["timeline"]]
    )
    checks["ownership"] = (
        sketch["support_plane_id"] == plane["id"]
        and sketch_feature["sketch_id"] == feature["sketch_id"] == sketch["id"]
        and feature["input_feature_ids"]["$tuple"] == [sketch_feature["id"]]
        and sketch["closed_profile_entity_ids"]["$tuple"] == [{"$tuple": [circle["id"]]}]
        and body["final_feature_id"] == feature["id"]
        and body["material_id"] == material["id"]
    )
    center = circle["geometry"]["center"]
    world_profile = tuple(
        (sdk_basis["origin"][axis] + center["x"] * sdk_basis["x_axis"][axis]
         + center["y"] * sdk_basis["y_axis"][axis]) / 10
        for axis in "xyz"
    )
    checks["profile"] = (
        near(world_profile, observation["profile"]["center_world_cm"])
        and near((circle["geometry"]["radius"],), (observation["profile"]["radius_cm"] * 10,))
    )
    axial_center = observation["offset"] + (observation["first"] - observation["second"]) / 2
    checks["centroid"] = near(
        tuple(a + b * axial_center for a, b in zip(world_profile, vector(definition["direction"]), strict=True)),
        observation["center_cm"],
    )
    checks["solid"] = (
        topology["valid"] is True and topology["solid_count"] == observation["body_count"] == 1
        and observation["body_solid"] is True and topology["shell_count"] == 1
        and topology["face_count"] == 3 and topology["edge_count"] == topology["vertex_count"] == 2
    )
    checks["volume"] = near((topology["volume"],), (observation["volume_cm3"] * 1000,))
    checks["area"] = near((topology["surface_area"],), (observation["area_cm2"] * 100,))
    checks["bounds"] = all(
        near(vector(topology["bounding_box"][side]), tuple(coord * 10 for coord in expected))
        for side, expected in zip(("minimum", "maximum"), observation["bounds_cm"], strict=True)
    )
    checks["qualification"] = document["metadata"] == {
        "fusion.read_only": True, "kit.research_read_status": "unqualified"
    }
    return checks


def compare_group(group, source, replay, prior):
    capture_raw = (source / "Capture.json").read_bytes()
    manifest_raw = (source / "Evidence/Corpus.json").read_bytes()
    manifest = json.loads(manifest_raw)
    summary = json.loads((replay / "summary.json").read_bytes())
    if summary["manifest_sha256"] != digest(manifest_raw) or summary["allow_partial"] is not False:
        raise ValueError(f"{group} does not match the pinned strict manifest")
    by_asset = {Path(asset["path"]).name: asset for asset in manifest["assets"]}
    by_replay = {Path(asset["path"]).name: asset for asset in summary["assets"]}
    by_capture = {
        archive["file"]: (case, archive)
        for case in json.loads(capture_raw)["cases"] for archive in case["archives"]
    }
    if by_asset.keys() != by_replay.keys() or by_asset.keys() != by_capture.keys():
        raise ValueError(f"{group} does not cover every manifest and capture archive")
    rows = []
    for name, native in by_asset.items():
        case, archive = by_capture[name]
        edition = next((role for role in ("first", "second", "offset") if name.endswith("_edit_" + role + ".f3d")), None)
        stage = "edit_" + edition if edition else "restore_offset" if name.endswith("_restored.f3d") else "baseline"
        measurement = next(value["value"] for value in case["observations"] if value["stage"] == stage)
        actual = by_replay[name]
        frame = case["spec"]["basis"]
        row = dict(path=native["path"], input_sha256=archive["sha256"], frame=frame,
                   case=case["id"], stage=stage, sealed_holdout=case["id"].startswith("holdout"),
                   outcome=actual["outcome"])
        if actual["outcome"] != "decoded":
            row.update(reason=actual["reason"], checks={"strict_read": False})
            rows.append(row)
            continue
        document_raw = (replay / actual["directory"] / "document.json").read_bytes()
        receipt = json.loads((replay / actual["directory"] / "receipt.json").read_bytes())
        document = json.loads(document_raw)
        checks = compare_document(document, case, measurement)
        checks["strict_read"] = actual["reader_mode"] == receipt["reader_mode"] == "strict"
        checks["hash_binding"] = (
            native == receipt["source"]
            and archive["sha256"] == native["sha256"] == document["source"]["sha256"]
            and digest(document_raw) == actual["neutral_sha256"] == receipt["neutral_sha256"]
            and all(receipt[key] == summary[key] for key in ("sdk_revision", "sdk_sources_sha256", "corpus_revision", "manifest_sha256"))
        )
        checks["receipt_scope"] = (
            receipt["semantic_qualification"] == "unverified"
            and receipt["portable_complete"] is False
            and receipt["native_acceptance"] == "not_established"
        )
        if frame == "XY":
            checks["legacy_document_unchanged"] = prior[native["path"]]["document_sha256"] == actual["neutral_sha256"]
        else:
            checks["prior_placement_boundary"] = (
                prior[native["path"]]["outcome"] == "rejected"
                and prior[native["path"]]["reason"] == "Native Fusion profile requires identity placement"
            )
        row.update(neutral_sha256=actual["neutral_sha256"], checks=checks)
        rows.append(row)
    return {
        "source_revision": summary["corpus_revision"],
        "capture_sha256": digest(capture_raw),
        "manifest_sha256": summary["manifest_sha256"],
        "sdk_revision": summary["sdk_revision"],
        "sdk_sources_sha256": summary["sdk_sources_sha256"],
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description="Compare strict pinned Fusion offset replays against recorded API captures")
    parser.add_argument("checkout", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    fusion = args.checkout / "re/Fusion"
    source = fusion / "OffsetStart20261127"
    prior = {
        row["path"]: row
        for row in json.loads((fusion / "OffsetAdmission20261127/Evidence/Admission.json").read_bytes())["rows"]
    }
    groups = {
        group: compare_group(group, root, args.run / group, prior)
        for group, root in (("Initial", source), ("Expanded", source / "Expansion"))
    }
    rows = [row for group in groups.values() for row in group["rows"]]
    checks = [passed for row in rows for passed in row["checks"].values()]
    result = {
        "models": False,
        "new_native_measurement": False,
        "native_acceptance": "not_established",
        "source_files": len(rows),
        "frames": Counter(row["frame"] for row in rows),
        "framed_holdouts": sum(row["frame"] != "XY" and row["sealed_holdout"] for row in rows),
        "outcomes": Counter(row["outcome"] for row in rows),
        "comparisons": len(checks),
        "failed_comparisons": len(checks) - sum(checks),
        "groups": groups,
    }
    args.report.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({key: value for key, value in result.items() if key != "groups"}, sort_keys=True))
    return int(result["failed_comparisons"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
