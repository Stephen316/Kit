import argparse
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
MODEL_DIR = "SwarmFusionPublicSpanEndpointNative20261201"


def digest(value):
    return sha256(value).hexdigest()


def select_sdk(sdk, expected):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(sdk), *args], text=True).strip()

    assert git("rev-parse", "HEAD") == expected
    assert not git("status", "--porcelain", "--", "src/convert", "src/interchange")
    sys.path.insert(0, str(sdk / "src"))
    import convert

    assert Path(convert.__file__).resolve().is_relative_to(sdk / "src")


def values(fields):
    result = {field.FieldName: field.Value for field in fields}
    assert len(result) == len(fields)
    return result


def describe_appearance(asset):
    props = values(asset.Properties)
    tint = props["opaque_albedo"]
    return {
        "instance_id": asset.InstanceId,
        "definition_id": asset.DefinitionId,
        "name": values(asset.Definitions)["UIName"],
        "rgba": [channel.hex() for channel in (
            tint.RedValue, tint.GreenValue, tint.BlueValue, tint.AlphaValue,
        )],
        "roughness": props["surface_roughness"].hex(),
        "surface_color_space": props["surface_albedo_colorspace"],
    }


def refuse(action):
    from convert.adapters.registry.RegistryErrors import NotFoundError

    try:
        action()
    except (ValueError, NotFoundError) as error:
        return {"error": type(error).__name__, "detail": str(error)}
    raise AssertionError("an unsupported material or source graph was admitted")


def audit_archive(root, row):
    from convert import open_document, write_document
    from convert.adapters.Fusion.Authoring.PrepareNeutral import PrepareNeutral
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
    from convert.Formats.Fusion.DocumentCodec.Reading.Materials.ResolveMatAsset import ResolveMatAsset

    archive = root / row["path"]
    payload = archive.read_bytes()
    assert digest(payload) == row["sha256"]
    native = ReadDocument(payload)
    graph = BuildGraph(native)
    selected = SelectExtrusion(graph)
    physical = ObjectFields(selected.BodyNode.Fields["physicalMaterial"])
    visual = ObjectFields(selected.BodyNode.Fields["visualMaterial"])
    manager = graph.Resolve(physical["ProteinAssetManager"])
    assert graph.Resolve(visual["ProteinAssetManager"]) == manager
    assert visual["UseCustomizedColor"] is False
    part, = (item for item in native.Materials
             if item.Name == "ProteinAssets.BlobParts/" + manager.Fields["partName"])
    physical_asset = ResolveMatAsset(part.Package, physical["assetReference"])
    active = ResolveMatAsset(part.Package, visual["assetReference"])
    aspects, = (prop.Connections for prop in physical_asset.Properties
                if prop.FieldName == "physmat_aspects")
    assert aspects.Enabled is True
    targets = [ResolveMatAsset(part.Package, key) for key in aspects.Targets]
    intrinsic, = (asset for asset in targets if asset.AssetRole == "materialappearance")
    structural, = (asset for asset in targets if asset.AssetRole == "Structural")
    density = values(structural.Properties)["structural_Density"]
    assert density.UnitCode == 69633
    active_fields, intrinsic_fields = map(describe_appearance, (active, intrinsic))
    expected_id = f"{manager.Identity}:material:{physical_asset.InstanceId}:{active.InstanceId}"
    physical_name = values(physical_asset.Properties).get("physmat_Label") or values(physical_asset.Definitions)["UIName"]

    projected = open_document(payload, source_format="fusion.f3d", strict=True)
    (material,), (body,) = projected.materials, projected.bodies
    assert projected.source.sha256 == row["sha256"] and projected.source.path == ""
    assert dict(projected.metadata) == {"fusion.read_only": True}
    assert material.id == body.material_id == expected_id
    assert material.name == physical_name and material.Density.hex() == density.Magnitude.hex()
    assert [channel.hex() for channel in material.ColorValue] == active_fields["rgba"]
    assert body.final_feature_id == projected.feature_timeline[-1].id
    assert projected.feature_timeline[-1].OutputBodyIds == ()
    assert (active_fields["rgba"] != intrinsic_fields["rgba"]) == (row["category"] == "body_override")
    assert (active.InstanceId == intrinsic.InstanceId) == (row["category"] == "prepared")

    persisted = open_document(projected.to_json().encode(), source_format="interchange.json")
    assert persisted == projected
    destination = BytesIO(b"preserve me")
    write_refusal = refuse(lambda: write_document(
        persisted, destination, destination_format="fusion.f3d", overwrite=True,
    ))
    assert destination.getvalue() == b"preserve me"
    return {
        "archive_sha256": row["sha256"],
        "category": row["category"],
        "manager_id": manager.Identity,
        "physical_instance_id": physical_asset.InstanceId,
        "physical_name": material.name,
        "density_si_binary64": material.Density.hex(),
        "body_id": body.id,
        "final_feature_id": body.final_feature_id,
        "material_id": material.id,
        "active_appearance": active_fields,
        "intrinsic_appearance": intrinsic_fields,
        "package_asset_count": len(part.Package.Assets),
        "strict_source_metadata": dict(projected.metadata),
        "persisted_public_write_refusal": write_refusal,
        "prepared_input_refusal": refuse(lambda: PrepareNeutral(persisted)),
    }, projected


def model_checks(root, projection):
    from convert import open_document
    from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import CheckSpanRead, ReadSpanSpec

    payload = (root / MODEL_DIR / "PaletteCyanDiscovery.json").read_bytes()
    assert digest(payload) == "fab778357cbde579cd668256196f24a395c4c5b7fbb8ae26fb663f5d0b7a05d7"
    model = open_document(payload, source_format="interchange.json")
    (material,), (body,) = model.materials, model.bodies
    request = ReadSpanSpec(model)
    rebound = replace(model, materials=(replace(material, EntityId="new-local-material"),),
                      bodies=(replace(body, material_id="new-local-material"),))
    assert ReadSpanSpec(rebound) == request
    CheckSpanRead(request, model, projection)
    CheckSpanRead(request, rebound, projection)
    checks = {
        "dangling_body_material_ref": replace(model, bodies=(replace(body, material_id="absent"),)),
        "missing_body_material_ref": replace(model, bodies=(replace(body, material_id=None),)),
        "missing_material_record": replace(model, materials=()),
        "extra_material_record": replace(model, materials=(material, replace(material, EntityId="unused"))),
        "material_id_collides_with_body": replace(model, materials=(replace(material, EntityId=body.id),),
                                                 bodies=(replace(body, material_id=body.id),)),
        "native_ownership_in_model_attributes": replace(model, bodies=(replace(body, attributes={"intrinsic": True}),)),
        "unqualified_model": replace(model, metadata={"kit.research_read_status": "unqualified"}),
        "native_provenance": replace(model, source=projection.source),
    }
    mismatches = {
        "different_physical_name": replace(material, EntityName="Another physical label"),
        "different_density": replace(material, Density=material.Density + 1),
        "different_effective_rgba": replace(material, ColorValue=(1.0, *material.ColorValue[1:])),
    }
    for label, item in mismatches.items():
        updated = replace(model, materials=(item,))
        difference = ReadSpanSpec(updated)
        assert difference != request
        checks[label] = refuse(lambda: CheckSpanRead(difference, updated, projection))
    return {
        "model_sha256": digest(payload),
        "matched_relabelled_logical_pair": True,
        "refusals": {key: value if isinstance(value, dict) else refuse(lambda: ReadSpanSpec(value))
                     for key, value in checks.items()},
    }


def audit(root, sdk):
    packet = (HERE / "Inputs.json").read_bytes()
    plan = json.loads(packet)
    select_sdk(sdk, plan["sdk_revision"])
    evidence = {}
    projections = {}
    for row in plan["archives"]:
        evidence[row["case"]], projections[row["case"]] = audit_archive(root, row)
    for case in ("Cyan", "Red"):
        initial, restored = (evidence[case + stage] for stage in ("Prepared", "Restored"))
        for key in ("physical_instance_id", "physical_name", "density_si_binary64", "body_id", "final_feature_id"):
            assert initial[key] == restored[key]
        for key in ("rgba", "roughness", "name", "definition_id", "surface_color_space"):
            assert initial["active_appearance"][key] == restored["active_appearance"][key]
        assert initial["material_id"] != restored["material_id"]
        assert restored["active_appearance"]["instance_id"].endswith("_Post2015")
    return {
        "sdk_revision": plan["sdk_revision"],
        "input_sha256": digest(packet),
        "archive_observations": evidence,
        "model_checks": model_checks(root, projections["CyanPrepared"]),
        "changes_public_qualification": False,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Replay exact body-linked Fusion material semantics without running Fusion.")
    cli.add_argument("--evidence-root", type=lambda value: Path(value).resolve(), required=True)
    cli.add_argument("--sdk", type=lambda value: Path(value).resolve(), required=True)
    args = cli.parse_args()
    print(json.dumps(audit(args.evidence_root, args.sdk), indent=2, sort_keys=True))
