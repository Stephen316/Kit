import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import inf, nextafter
from pathlib import Path
import subprocess
import sys


SDK = "71ef7ffd6421fbf92bde3f3e3064982df695c125"
SUMMARY = {
    "Blue": "a9744aeebb6273a2fc4d34ae019b6ec62cdd0e46076cb5e131c111da1d014dd4",
    "Green": "9e4c7fbb3c2a09b8627893a1e0a626016c5819ac918bfdaf02dc55b67da36350",
}


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name} does not match the evidence seal")
    return value


def refusal(call, expected):
    try:
        call()
    except ValueError as error:
        if expected not in str(error):
            raise
        return str(error)
    raise AssertionError(f"expected refusal containing {expected}")


def field(record, label, value):
    assert sum(item.FieldName == label for item in record.Fields) == 1
    return replace(record, Fields=tuple(
        replace(item, Value=value) if item.FieldName == label else item
        for item in record.Fields
    ))


def node_field(graph, node, label, value):
    (group,) = (group for group in node.Groups
                if any(item.FieldName == label for item in group.Fields))
    changed = replace(node, Groups=tuple(field(candidate, label, value) if candidate is group
                                        else candidate for candidate in node.Groups))
    key = node.SegmentId, node.ObjectId
    return replace(graph, Nodes={**graph.Nodes, key: changed})


def texture_contrasts(value, digest):
    from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.HasTextureState import HasTextureState
    from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanProof import ReadSpanProof
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.GraphValues import MappingItems
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion

    graph = BuildGraph(ReadSpanProof(value, digest))
    body = SelectExtrusion(graph).BodyNode
    root = graph.Resolve(body.Fields["textureMapping"], body.SegmentId)
    assert HasTextureState(graph, body) is True

    no_active = node_field(graph, root, "activeLayer", 2)
    result = {"active_layer": refusal(lambda: HasTextureState(no_active, body),
                                      "unsupported active layer")}

    layers = root.Fields["layers"]
    asm, wood = MappingItems(layers)
    crossed = replace(layers, Entries=(replace(asm, Second=wood.Second), replace(wood, Second=asm.Second)))
    swapped = node_field(graph, root, "layers", crossed)
    result["typed_roles_exchanged"] = refusal(lambda: HasTextureState(swapped, body),
                                              "unsupported owner graph")

    assembly = graph.Resolve(asm.Second, root.SegmentId)
    box = assembly.Fields["textureMappingBoundingBox"]
    (group,) = box.Groups
    (upper,) = (item.Value for item in group.Fields if item.FieldName == "max")
    (before,) = (item.Value for item in upper.Fields if item.FieldName == "x")
    after = nextafter(before, inf)
    revised = replace(box, Groups=(field(group, "max", field(upper, "x", after)),))
    moved = node_field(graph, assembly, "textureMappingBoundingBox", revised)
    result["one_cache_one_ulp"] = {
        "from": before.hex(), "to": after.hex(),
        "refusal": refusal(lambda: HasTextureState(moved, body), "inconsistent layer state"),
    }
    assert HasTextureState(graph, body) is True
    return result


def alias_facts(payload, digest):
    from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanProof import ReadSpanProof
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import IndexSchemas
    from convert.Formats.Fusion.DocumentCodec.Reading.Materials.ResolveMatAsset import ResolveMatAsset

    doc = ReadSpanProof(payload, digest)
    graph = BuildGraph(doc)
    context = SelectExtrusion(graph)
    fields = ObjectFields(context.BodyNode.Fields["visualMaterial"])
    part, = doc.Materials
    manager = graph.Resolve(fields["ProteinAssetManager"])
    assert part.Name == "ProteinAssets.BlobParts/" + manager.Fields["partName"]
    root = fields["assetReference"]
    generic, = (asset for asset in part.Package.Assets if asset.InstanceId == root)
    active = ResolveMatAsset(part.Package, root)
    assert active.InstanceId == root + "_Post2015"
    assert generic.SchemaName == "GenericSchema" and generic.DefinitionId == "Generic"
    assert active.SchemaName == "PrismOpaqueSchema"
    props = {item.FieldName: item for item in generic.Properties}
    active_props = {item.FieldName: item for item in active.Properties}
    assert fields["proteinMaterialID"] == active.DefinitionId
    assert fields["libraryID"] == active_props["AssetLibID"].Value
    assert props["generic_diffuse"].Value == active_props["opaque_albedo"].Value
    assert props["generic_reflectivity_at_0deg"].Value == active_props["opaque_f0"].Value
    resolved_schemas = IndexSchemas(part.Package.Schemas)
    return {
        "props": props, "definitions": generic.Definitions, "assets": len(part.Package.Assets),
        "schemas": tuple(resolved_schemas[name] for name in ("GenericSchema", "RenderMaterialSchema")),
    }


def stock_contrast(saved, saved_digest, stock, stock_digest):
    from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckAliasPair import CheckAliasPair

    generated, control = alias_facts(saved, saved_digest), alias_facts(stock, stock_digest)
    props, other = generated["props"], control["props"]
    assert props["generic_diffuse"] == other["generic_diffuse"]
    assert generated["schemas"] == control["schemas"]
    assert generated["definitions"] == control["definitions"]
    differences = sorted(name for name in props.keys() | other.keys()
                         if props.get(name) != other.get(name))
    assert differences and generated["assets"] != control["assets"]
    color = props["generic_diffuse"].Value
    return {
        "rgba": [color.RedValue, color.GreenValue, color.BlueValue, color.AlphaValue],
        "nonmatching_legacy_fields": differences,
        "swatch": [props["swatch"].Value, other["swatch"].Value],
        "asset_counts": [generated["assets"], control["assets"]],
        "refusal": refusal(lambda: CheckAliasPair(saved, saved_digest, stock, stock_digest),
                           "material override or owner"),
    }


def replay(root, sdk):
    if subprocess.check_output(["git", "-C", str(sdk), "rev-parse", "HEAD"], text=True).strip() != SDK:
        raise ValueError("use the pinned verification SDK")
    if subprocess.check_output(["git", "-C", str(sdk), "status", "--porcelain", "--", "src"], text=True).strip():
        raise ValueError("verification SDK sources have local changes")
    sys.path.insert(0, str(sdk / "src"))
    import convert
    from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckAliasPair import CheckAliasPair

    assert Path(convert.__file__).resolve().is_relative_to(sdk / "src")
    results = {}
    derivatives = {}
    for case, seal in SUMMARY.items():
        folder = root / f"FusionRoleControl{case}V2Native"
        summary = json.loads(pinned(folder / f"{case}V2NativeSummary.json", seal))
        stages = {row["phase"]: row for row in summary["native_stages"]}
        paths = {
            "d1_edited": ("ProbeD1Candidate", "Edited.f3d"),
            "d1_restored": ("ProbeD1Candidate", "Restored.f3d"),
            "d3_edited": ("ProbeD3Candidate", "Edited.f3d"),
            "d3_restored": ("ProbeD3Candidate", "Restored.f3d"),
            "before": ("ControlBefore", "Control.f3d"),
            "after": ("ControlAfter", "Control.f3d"),
        }
        paths = {label: (folder / stage / name, stages[stage]["archives"][name])
                 for label, (stage, name) in paths.items()}
        archives = {key: (pinned(path, digest), digest) for key, (path, digest) in paths.items()}
        baseline = archives["d1_edited"]
        derivatives[case] = baseline
        for key in ("d1_restored", "d3_edited", "d3_restored"):
            CheckAliasPair(*baseline, *archives[key])
        results[case] = {
            "summary_sha256": seal,
            "archives": {label: {"relative_path": path.relative_to(root).as_posix(), "sha256": digest}
                         for label, (path, digest) in paths.items()},
            "genuine_generated_alias_pair_passes": 3,
            "same_color_stock_archive_refusals": {
                key: stock_contrast(*baseline, *archives[key]) for key in ("before", "after")
            },
            "typed_graph_texture_refusals": {
                key: texture_contrasts(*archives[key]) for key in ("d1_edited", "d3_restored")
            },
        }
        for path, digest in paths.values():
            pinned(path, digest)
    CheckAliasPair(*derivatives["Blue"], *derivatives["Green"])
    return {"sdk": SDK, "cases": results, "cross_cohort_alias_pair_passes": 1,
            "qualified_publication": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Replay sealed Blue and Green material and mapping negatives.")
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--sdk", type=Path, required=True)
    arguments = parser.parse_args()
    result = replay(arguments.evidence_root.resolve(), arguments.sdk.resolve())
    sys.stdout.buffer.write((json.dumps(result, indent=2, allow_nan=False, sort_keys=True) + "\n").encode())
