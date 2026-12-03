import argparse
from dataclasses import replace
from hashlib import sha256
import importlib
import json
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid5

from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import CheckSpanRead, ReadSpanSpec
from convert.adapters.Fusion.Bridge.ReadStrict import ReadStrict
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields, SeriesItems
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.adapters.base.ReadOptions import ReadOptions
from convert.Formats.Fusion.DocumentCodec.Materials.BuildMatAsset import BuildMatAsset
from convert.Formats.Fusion.DocumentCodec.Materials.BuildMaterial import SchemaClosure
from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import IndexSchemas, MakeFamily
from convert.Formats.Fusion.DocumentCodec.Materials.MatProperties import FinishProps
from convert.Formats.Fusion.DocumentCodec.Materials.PlanMaterial import FinishSchema
from convert.Formats.Fusion.DocumentCodec.Materials.ProjectMaterial import ProjectMaterial
from convert.Formats.Fusion.DocumentCodec.Materials.SchemaFields import SchemaFields
from convert.Formats.Fusion.DocumentCodec.Materials.VisualValue import VisualValue
from convert.Formats.Fusion.DocumentCodec.Materials.Vocabulary.ReadMatSchema import ReadMatSchema
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.MaterialCodec.Models.ColorValue import ColorValue
from convert.Formats.Fusion.MaterialCodec.Models.PropertyValue import PropertyValue
from convert.Formats.Fusion.MaterialCodec.Package.MakePackage import MakePackage
from convert.Formats.Fusion.MaterialCodec.Package.SchemaModels import SchemaModels
from interchange.document.Models.DocumentModel import CadDocument

INTRINSIC = ColorValue(1.0, 0.0, 1.0, 1.0)
MODULE = importlib.import_module("convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.PrepareSpan")

def rgba(color):
    return [color.RedValue, color.GreenValue, color.BlueValue, color.AlphaValue]

def stage_distinct(author, active_spec):
    material = author.Materials
    identity = material.Identity
    package = material.Package
    namespace = UUID(identity.PackageId)
    iid = str(uuid5(namespace, "kit:fusion:direct-body-appearance:instance"))
    did = str(uuid5(namespace, "kit:fusion:direct-body-appearance:definition"))
    schemas = ReadMatSchema()
    indexed = IndexSchemas(schemas)
    schema, local = FinishSchema(active_spec.Finish, indexed)
    assert local == "Opaque"
    props = FinishProps(active_spec, SchemaFields(schema, indexed), local)
    family = MakeFamily(schema, iid, did, active_spec.NameValue + " Appearance", (PropertyValue("AssetLibID", identity.LibraryId), *props), indexed)
    asset = BuildMatAsset(family, indexed, SchemaModels(schemas))
    assets = (*package.Assets, asset)
    extended = MakePackage(identity.PackageId, identity.AssetId, package.RootCore.Created, SchemaClosure(tuple(a.SchemaName for a in assets), schemas), assets)
    assert extended.Assets[:-1] == package.Assets
    visual = VisualValue(author)
    visual[0]["fields"].update(assetReference=iid, proteinMaterialID=did, CustomizedColor=dict(zip(("red", "green", "blue", "alpha"), rgba(active_spec.Color), strict=True)))
    author.Materials = replace(material, Package=extended)
    author.Change("body", visualMaterial=visual)
    author.Change("protein", VisualMaterialAssetReferences=[iid])
    return author

def author_split(request):
    original = MODULE.DraftSpan
    physical = replace(request.Material, Color=INTRINSIC, Finish=replace(request.Material.Finish, NameValue=request.Material.NameValue + " Intrinsic"))
    probe_request = replace(request, Material=physical)
    def experiment(plan, inputs):
        return stage_distinct(original(plan, inputs), request.Material)
    with patch.object(MODULE, "DraftSpan", experiment):
        return MODULE.PrepareSpan(probe_request)

def typed_read(payload, model, request, split):
    doc = ReadStrict(payload, ReadOptions())
    CheckSpanRead(request, model, doc)
    native = ReadDocument(payload)
    part, = native.Materials
    graph = BuildGraph(native)
    ctx = SelectExtrusion(graph)
    mgr = graph.OneClass("ProteinAssetManager")
    physical = ObjectFields(ctx.BodyNode.Fields["physicalMaterial"])
    active = ObjectFields(ctx.BodyNode.Fields["visualMaterial"])
    assert SeriesItems(mgr.Fields["PhysicalMaterialAssetReferences"]) == (physical["assetReference"],)
    assert SeriesItems(mgr.Fields["VisualMaterialAssetReferences"]) == (active["assetReference"],)
    assert SeriesItems(mgr.Fields["PhysicalMaterialRefCountVector"]) == (1,)
    assert SeriesItems(mgr.Fields["VisualMaterialRefCountVector"]) == (1,)
    p = next(a for a in part.Package.Assets if a.InstanceId == physical["assetReference"])
    targets = next(x.Connections for x in p.Properties if x.FieldName == "physmat_aspects").Targets
    intrinsic, = (a for a in part.Package.Assets if a.InstanceId in targets and a.AssetRole == "materialappearance")
    visual, = (a for a in part.Package.Assets if a.InstanceId == active["assetReference"] and a.AssetRole == "materialappearance")
    physical_spec = ProjectMaterial(part.Package, p.InstanceId)
    assert physical_spec.NameValue == request.Material.NameValue and physical_spec.Density.hex() == request.Material.Density.hex()
    assert physical_spec.Color == (INTRINSIC if split else request.Material.Color)
    assert (intrinsic.InstanceId != visual.InstanceId) is split
    assert (intrinsic.DefinitionId != visual.DefinitionId) is split
    assert len(part.Package.Assets) == (4 if split else 3)
    assert active["UseCustomizedColor"] is False
    assert intrinsic.SchemaName == visual.SchemaName == "PrismOpaqueSchema"
    assert not any(a.SchemaName=="GenericSchema" or a.InstanceId.endswith("_Post2015") for a in part.Package.Assets)
    return dict(physical_id=p.InstanceId, physical_definition=p.DefinitionId, intrinsic_id=intrinsic.InstanceId, intrinsic_definition=intrinsic.DefinitionId, active_id=visual.InstanceId, active_definition=visual.DefinitionId, package_assets=len(part.Package.Assets), intrinsic_rgba=rgba(physical_spec.Color), effective_rgba=list(doc.materials[0].ColorValue), snapshot_present=len(native.Snapshots)==1, result_body_feature=doc.bodies[0].final_feature_id, density_kg_m3=physical_spec.Density)

def read_model(path):
    model = CadDocument.from_json(path.read_text(encoding="utf-8"))
    return model, ReadSpanSpec(model)


def describe(payload, filename, model, request, split):
    return {
        "file": filename,
        "sha256": sha256(payload).hexdigest(),
        "bytes": len(payload),
        "typed": typed_read(payload, model, request, split),
    }


def emit(model_path, destination):
    model, request = read_model(model_path)
    destination.mkdir(parents=True, exist_ok=False)
    results = {}
    for label, factory in (
        ("SharedControl", MODULE.PrepareSpan),
        ("DistinctCandidate", author_split),
    ):
        payload = factory(request)
        filename = f"{label}.f3d"
        results[label] = describe(payload, filename, model, request, label == "DistinctCandidate")
        with (destination / filename).open("xb") as file:
            file.write(payload)
    return {
        "schema": "fusion-direct-modern-body-finish-probe-output-v1",
        "model_sha256": sha256(model.to_json(indent=None).encode()).hexdigest(),
        "candidate_measured": False,
        "paths": results,
    }


def audit(model_path, evidence_root, packet_path):
    model, request = read_model(model_path)
    packet = json.loads(packet_path.read_bytes())
    if sha256(model.to_json(indent=None).encode()).hexdigest() != packet["model_sha256"]:
        raise ValueError("Neutral model does not match the frozen packet")
    for label in ("SharedControl", "DistinctCandidate"):
        filename = f"{label}.f3d"
        payload = (evidence_root / filename).read_bytes()
        observed = describe(payload, filename, model, request, label == "DistinctCandidate")
        if observed != packet["paths"][label]:
            raise ValueError(f"{label} bytes or typed graph differ from the frozen packet")
    return {"frozen_packet_reverified": True, "archives": 2, "model_sha256": packet["model_sha256"]}


def main():
    parser = argparse.ArgumentParser(description="Research direct modern Fusion body appearance ownership")
    commands = parser.add_subparsers(dest="command", required=True)
    emitter = commands.add_parser("emit", help="generate new research archives into a new directory")
    emitter.add_argument("model", type=Path)
    emitter.add_argument("destination", type=Path)
    auditor = commands.add_parser("audit", help="strictly recheck the frozen archives without writing")
    auditor.add_argument("model", type=Path)
    auditor.add_argument("evidence_root", type=Path)
    auditor.add_argument("packet", type=Path)
    options = parser.parse_args()
    if options.command == "emit":
        result = emit(options.model, options.destination)
    else:
        result = audit(options.model, options.evidence_root, options.packet)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
