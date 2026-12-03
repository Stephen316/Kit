import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


NATIVE = "SwarmNativeModelOnlyLifecycle20261201/DirectModernBodyFinishNativeDiagnostic"
PROBES = "SwarmFusionDirectModernBodyFinish20261201"
BASE = "73478d86b9e16d2384b2fbbab5fc0fffddc694bd"
SUMMARY = "f5279cefea13246c00148047fcb52b70104b566c41d6ea030bbe67451e5ddea8"
FULL_WIRE = "c09d1b8712888a63017aef17654b212b5b517545e6e20f4dea0b8662422fb9fd"


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name} sha256 mismatch")
    return data


def wire(value):
    from interchange.serialization.EncodeData import ToData
    return ToData(value)


def hash_value(value):
    return sha256(json.dumps(wire(value), sort_keys=True, allow_nan=False, separators=(",", ":")).encode()).hexdigest()


def asset_record(asset):
    definitions = {field.FieldName: field for field in asset.Definitions}
    props = {field.FieldName: field for field in asset.Properties}
    assert len(definitions) == len(asset.Definitions) and len(props) == len(asset.Properties)
    return {
        "instance": asset.InstanceId,
        "definition": asset.DefinitionId,
        "role": asset.AssetRole,
        "schema": asset.SchemaName,
        "name": definitions["UIName"].Value,
        "version": definitions["VersionGUID"].Value,
        "library": props["AssetLibID"].Value,
        "definitions_digest": hash_value(definitions),
        "properties_digest": hash_value(props),
        "connections": {
            name: {"enabled": field.Connections.Enabled, "targets": field.Connections.Targets}
            for name, field in props.items() if field.Connections is not None
        },
        "witness_values": {name: wire(props[name].Value) for name in (
            "physmat_Label", "structural_Density", "generic_diffuse",
            "generic_reflectivity_at_0deg", "opaque_albedo", "opaque_f0", "surface_roughness",
        ) if name in props},
    }


def inspect(payload):
    from convert import open_document
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import IndexSchemas
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
    from convert.Formats.Fusion.DocumentCodec.Reading.Materials.ResolveMatAsset import ResolveMatAsset

    native = ReadDocument(payload)
    graph = BuildGraph(native)
    ctx = SelectExtrusion(graph)
    phys = ObjectFields(ctx.BodyNode.Fields["physicalMaterial"])
    vis = ObjectFields(ctx.BodyNode.Fields["visualMaterial"])
    manager = graph.Resolve(phys["ProteinAssetManager"])
    assert graph.Resolve(vis["ProteinAssetManager"]) == manager
    part, = (item for item in native.Materials
             if item.Name == "ProteinAssets.BlobParts/" + manager.Fields["partName"])
    package = part.Package
    assets = {asset.InstanceId: asset for asset in package.Assets}
    assert len(assets) == len(package.Assets)
    physical = ResolveMatAsset(package, phys["assetReference"])
    active = ResolveMatAsset(package, vis["assetReference"])
    for fields, asset in ((phys, physical), (vis, active)):
        lib, = (prop.Value for prop in asset.Properties if prop.FieldName == "AssetLibID")
        assert fields["libraryID"] == lib and fields["proteinMaterialID"] == asset.DefinitionId
    links, = (prop.Connections for prop in physical.Properties if prop.FieldName == "physmat_aspects")
    structural, intrinsic = (ResolveMatAsset(package, target) for target in links.Targets)
    resolved_roles = {"physical": physical, "structural": structural, "intrinsic": intrinsic, "active": active}
    if active.InstanceId != vis["assetReference"]:
        assert active.InstanceId == vis["assetReference"] + "_Post2015"
        assert assets[vis["assetReference"]].SchemaName == "GenericSchema"
        resolved_roles["legacy_active"] = assets[vis["assetReference"]]
    projected = open_document(payload, source_format="fusion.f3d", strict=True)
    (body,), (material,) = projected.bodies, projected.materials
    assert body.material_id == material.id and projected.source.sha256 == sha256(payload).hexdigest()
    mappings = {}
    for kind in ("ASMTextureMapping", "ProceduralWoodTextureMapping", "LayeredTextureMapping"):
        for node in graph.ByClass(kind):
            mappings[node.Identity] = {"class": kind, "fields": wire(node.Fields)}
    return {
        "archive": projected.source.sha256,
        "body": ctx.BodyNode.Identity,
        "manager": manager.Identity,
        "manager_fields": wire(manager.Fields),
        "body_physical": wire(phys),
        "body_visual": wire(vis),
        "default_component_physical": wire(ObjectFields(ctx.Component.Fields["defaultPhysicalMaterial"])),
        "face_appearance_map": wire(ctx.BodyNode.Fields["faceVisualMaterialByAttrTagID"]),
        "texture_root": wire(ctx.BodyNode.Fields["textureMapping"]),
        "texture_mappings": mappings,
        "strict_material": wire(material),
        "all_asset_ids": sorted(assets),
        "all_schemas": sorted(IndexSchemas(package.Schemas)),
        "resources": package.Resources is not None,
        "roles": {name: asset_record(asset) for name, asset in resolved_roles.items()},
    }, resolved_roles


def diffs(a, b):
    return {name: [wire(a.get(name)), wire(b.get(name))]
            for name in sorted(a.keys() | b.keys()) if wire(a.get(name)) != wire(b.get(name))}


def asset_delta(before, after):
    return {label: diffs({field.FieldName: field for field in getattr(before, label)},
                         {field.FieldName: field for field in getattr(after, label)})
            for label in ("Definitions", "Properties")}


def live(root, plan):
    observed = {}
    for row in plan["stages"]:
        stage = row["stage"]
        path = root / NATIVE / stage
        archive = read(path / "NativeStage.json", row["native_stage_sha256"])
        data = json.loads(archive)
        info = json.loads(read(path / "Dispatch.json", row["dispatch_sha256"]))
        read(path / "Transport.json", row["terminal_transport_sha256"])
        read(path / "Task.json", info["task_sha256"])
        assert data["status"] == row["native_status"] == "passed"
        assert data["input_sha256"] == info["source_sha256"] == row["input"]
        assert data["archives"] == row["archives"] and data["documents_after"] == 0
        records = {}
        for phase, obs in data["observations"].items():
            scene = obs["native_scene"]
            phys = scene["physical_material"]
            active = scene["appearance"]
            intrinsic = phys["intrinsic_appearance"]
            body, = obs["bodies"]
            assert body["material"] == {"id": phys["id"], "name": phys["name"]}
            assert body["appearance"] == {"id": active["id"], "name": active["name"]}
            assert all(f["appearance"] == body["appearance"] for f in scene["face_appearances"])
            assert sorted(f["surface_type"] for f in scene["face_appearances"]) == [0, 0, 1]
            assert all(f["source"] == scene["body_appearance_source"] for f in scene["face_appearances"])
            records[phase] = {
                "body_appearance_source": scene["body_appearance_source"],
                "physical": body["material"],
                "physical_label": phys["properties"]["physmat_Label"]["value"],
                "density_property": phys["properties"]["structural_Density"]["value"].hex(),
                "active": {**body["appearance"], "rgba": active["effective_rgba"], **active["traits"]},
                "intrinsic": {key: value for key, value in intrinsic.items() if key != "properties"},
                "appearance_inventory": sorted(scene["document_appearance_inventory"], key=lambda item: item["id"]),
                "material_inventory": sorted(scene["document_material_inventory"], key=lambda item: item["id"]),
                "boundingBox_cm": [[value.hex() for value in body[key]] for key in ("min_cm", "max_cm")],
                "preciseBoundingBox_cm": None,
                "cap_evidence": obs["literal_measurement"]["actual"]["cap_cm"],
                "observed_scope": obs["direct_finish_checks"],
            }
        observed[stage] = {
            "input": row["input"], "native_stage_sha256": row["native_stage_sha256"],
            "dispatch_sha256": row["dispatch_sha256"], "transport_sha256": row["terminal_transport_sha256"],
            "process_id": data["pid"], "observations": records,
        }
    assert len(observed) == 6 and sum(len(item["observations"]) for item in observed.values()) == 14
    return observed


def audit(root, sdk):
    if subprocess.check_output(["git", "-C", str(sdk), "rev-parse", "HEAD"], text=True).strip() != BASE:
        raise ValueError("use the pinned verification SDK")
    if subprocess.check_output(["git", "-C", str(sdk), "status", "--porcelain", "--", "src"], text=True).strip():
        raise ValueError("verification SDK sources have local changes")
    sys.path.insert(0, str(sdk / "src"))
    import convert
    assert Path(convert.__file__).resolve().is_relative_to(sdk / "src")
    summary = json.loads(read(root / NATIVE / "DiagnosticSummary.json", SUMMARY))
    full = json.loads(read(root / NATIVE / "FullMaterialWireAudit.json", FULL_WIRE))
    paths = {
        "SharedControl.f3d": f"{PROBES}/SharedControl.f3d",
        "DistinctCandidate.f3d": f"{PROBES}/DistinctCandidate.f3d",
        "Edited.f3d": f"{NATIVE}/SplitOpenEditRestore/Edited.f3d",
        "Restored.f3d": f"{NATIVE}/SplitOpenEditRestore/Restored.f3d",
        "contrast": "SwarmNativeModelOnlyLifecycle20261201/EndpointOpaqueCyanControl/ControlOnly/Control.f3d",
    }
    recorded = {name: item["strict_and_complete_package_audit"]["native_archive_sha256"]
                for name, item in full["archives"].items()}
    assert recorded["DistinctCandidate.f3d"] == summary["stages"][2]["input"]
    assert recorded["SharedControl.f3d"] == summary["stages"][1]["input"]
    assert all(recorded[key] == summary["stages"][2]["archives"][key]
               for key in ("Edited.f3d", "Restored.f3d"))
    recorded["contrast"] = summary["stages"][0]["input"]
    assert recorded["contrast"] == summary["stages"][-1]["input"]
    parsed = {name: inspect(read(root / rel, recorded[name])) for name, rel in paths.items()}
    for name in full["archives"]:
        facts = full["archives"][name]
        observed, roles = parsed[name]
        assert facts["selected_body"] == observed["body"]
        assert facts["visual_reference"] == observed["body_visual"]["assetReference"]
        assert facts["strict_and_complete_package_audit"]["body_visual_asset"]["InstanceId"] == roles["active"].InstanceId
    initial = parsed["DistinctCandidate.f3d"][1]
    result = {
        name: {role: asset_delta(initial[role], saved[role]) for role in initial}
        for name, (_, saved) in parsed.items() if name in ("Edited.f3d", "Restored.f3d")
    }
    edited, restored = (parsed[name][1] for name in ("Edited.f3d", "Restored.f3d"))
    result["legacy_edited_to_restored"] = asset_delta(edited["legacy_active"], restored["legacy_active"])
    return {
        "verification_sdk": BASE, "historical_sdk": full["sdk_revision"],
        "diagnostic_summary_sha256": SUMMARY, "full_wire_audit_sha256": FULL_WIRE,
        "archive_analyses": {name: {**view, "relative_artifact_path": paths[name]} for name, (view, _) in parsed.items()},
        "exact_asset_deltas": result,
        "live_stages": live(root, summary), "precise_bounding_box_observed": False,
        "matching_independent_control": summary["native_control_material_matching"],
        "public_conversion_qualified": summary["public_conversion_qualified"],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Replay direct-modern Fusion material and live phase evidence.")
    cli.add_argument("--evidence-root", type=Path, required=True)
    cli.add_argument("--sdk", type=Path, required=True)
    args = cli.parse_args()
    rendered = json.dumps(audit(args.evidence_root, args.sdk.resolve()), indent=2, allow_nan=False, sort_keys=True)
    sys.stdout.buffer.write((rendered + "\n").encode())
