import argparse
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
PLAN = ROOT / "Plan.json"
sys.path.insert(0, str(ROOT.parent))
from ByteColor.Freeze import canonical, digest, select_runtime
from EndpointColor.Freeze import existing, variants
from Model import make_model


def binary32(value):
    return unpack("<f", pack("<f", value))[0]


def color_values(palette):
    assert tuple(palette) in {(191, 128, 64, 255), (204, 204, 204, 255)}
    return tuple(binary32(channel / 255) for channel in palette)


def rgba_channels(color):
    return color.RedValue, color.GreenValue, color.BlueValue, color.AlphaValue


def historical_controls(folder, control_groups):
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields, TextValue
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
    from convert.Formats.Fusion.DocumentCodec.Reading.Materials.ResolveMatAsset import ResolveMatAsset

    examined = []
    for group in control_groups:
        palette = group["rgba_bytes"]
        expected = color_values(palette)
        reciprocal = tuple(binary32(binary32(1 / 255) * channel) for channel in palette)
        assert (expected != reciprocal) == (palette[0] == 204)
        for stage in ("ControlBefore", "ControlAfter"):
            relative = f'{group["case"]}/{stage}/Control.f3d'
            payload = (folder / relative).read_bytes()
            actual = sha256(payload).hexdigest()
            assert actual == group[stage], f"historical control custody differs at {relative}"
            native = ReadDocument(payload)
            graph = BuildGraph(native)
            context = SelectExtrusion(graph)
            material = ObjectFields(context.BodyNode.Fields["visualMaterial"])
            manager = graph.Resolve(material["ProteinAssetManager"])
            part_name = "ProteinAssets.BlobParts/" + TextValue(manager.Fields["partName"])
            part, = (item for item in native.Materials if item.Name == part_name)
            asset = ResolveMatAsset(part.Package, TextValue(material["assetReference"]))
            observed = {item.FieldName: item.Value for item in asset.Properties}
            albedo = rgba_channels(observed["opaque_albedo"])
            surface = rgba_channels(observed["surface_albedo"])
            assert albedo == expected and surface == (1.0,) * 4
            assert observed["opaque_translucency"] is False
            assert observed["surface_roughness"] == 0.1225
            examined.append({
                "file": relative, "sha256": actual, "rgba_bytes": palette,
                "saved_opaque_albedo": albedo, "opaque_translucency": False,
                "saved_surface_albedo": surface, "saved_surface_roughness": observed["surface_roughness"],
                "rounded_reciprocal_result": reciprocal, "discriminates_rounded_reciprocal": albedo != reciprocal,
            })
    return examined


def freeze_model(case, baseline, finish, output):
    from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
    from interchange.document.Models.DocumentModel import CadDocument

    request = deepcopy(case)
    material = request["material"]
    palette = material.pop("rgba_bytes")
    rgba = color_values(palette)
    material["rgba"] = list(rgba)
    filename = case["case"] + ".json"
    target = output / filename
    document = make_model(request)
    target.write_bytes((document.to_json() + "\n").encode())
    restored = CadDocument.read_json(target)
    assert restored == document and restored.materials[0].ColorValue == rgba
    assert restored.bodies[0].material_id == restored.materials[0].id
    admitted = ReadSpanSpec(restored)
    assert rgba_channels(admitted.Material.Color) == rgba
    assert (admitted.Material.NameValue, admitted.Material.Density) == (material["name"], material["density_kg_per_m3"])
    assert [driver.name for driver in restored.parameters] == ["d1", "d2", "d3", "d4"]
    for driver in restored.parameters:
        assert driver.owner_id == restored.feature_timeline[-1].id
        assert driver.expression.source == baseline["expected_expression"][driver.name]
        if driver.name in baseline["exact_projected_drivers_mm"]:
            assert driver.value.value.hex() == baseline["exact_projected_drivers_mm"][driver.name]
    return {
        "case": case["case"], "held_out_geometry": case["held_out"], "file": filename,
        "source_sha256": digest(target), "admitted_neutral_model": True, "native_candidate_generated": False,
        "material_name": material["name"], "density_kg_per_m3": material["density_kg_per_m3"],
        "expected_appearance_name": material["name"] + " Appearance",
        "expected_effective_appearance_bytes": palette, "expected_opaque_albedo_colorproperty_bytes": palette,
        "expected_opacity_byte": 255, "portable_rgba": rgba,
        "portable_rgba_binary32_little_endian": [pack("<f", value).hex() for value in rgba],
        "portable_rgba_expanded_binary64": [value.hex() for value in rgba],
        "expected_saved_finish": {**finish, "opaque_albedo_rgba": rgba},
    }


def values_for_id(node, identity):
    if isinstance(node, dict):
        for child in node.values():
            yield from values_for_id(child, identity)
    elif isinstance(node, list):
        if ["id", identity] in node:
            yield dict(node)["val"]
            return
        for child in node:
            yield from values_for_id(child, identity)


def run(args):
    plan = json.loads(PLAN.read_bytes())
    analytic = json.loads(PLAN.read_bytes(), parse_float=Decimal, parse_int=Decimal)
    select_runtime(args.sdk, plan["sdk_revision"])
    previous = existing(args.previous)
    history = historical_controls(args.native_controls, plan["historical_control_groups"])
    report_bytes = subprocess.check_output(["git", "-C", str(args.sdk), "show", plan["prior_appearance_report"]])
    schema = args.sdk / "src/convert/Formats/Fusion/DocumentCodec/Materials/Vocabulary/MaterialSchemas.json"
    finish = plan["expected_native_finish"]
    roughness = list(values_for_id(json.loads(schema.read_bytes()), "surface_roughness"))
    assert roughness and all(float(value) == finish["surface_roughness"] for value in roughness)
    args.output.mkdir()
    golden, cases = {}, []
    for request, ideal in zip(plan["cases"], analytic["cases"], strict=True):
        shapes = variants(ideal)
        cases.append(freeze_model(request, shapes["baseline"], finish, args.output))
        golden[request["case"]] = shapes
    target = args.output / "Golden.json"
    target.write_bytes(canonical(golden))
    assert existing(args.previous) == previous and not list(args.output.glob("*.f3d"))
    return {
        "plan_sha256": digest(PLAN), "expectations_sha256": digest(target), "sdk_revision": plan["sdk_revision"],
        "material_schema_sha256": digest(schema), "prior_appearance_report_sha256": sha256(report_bytes).hexdigest(),
        "historical_controls": history, "cases": cases, "earlier_model_sha256": previous,
        "vendor_loadable": False, "application_usable": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Freeze saved-color neutral models from two previously witnessed palettes.")
    for name in ("sdk", "native-controls", "output"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--previous", action="append", type=lambda value: Path(value).resolve(), required=True)
    args = parser.parse_args()
    payload = canonical(run(args))
    (args.output / "IntakeModels.json").write_bytes(payload)
    sys.stdout.buffer.write(payload)
