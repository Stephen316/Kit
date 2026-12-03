"""Generate a source-free circular span with exactly four feature-owned literals."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4

from Generate import (
    Request,
    align_live_surface_roles,
    bind_snapshot,
    set_cylinder_mass,
    span_tags,
)
from Snapshot import assemble_topology, tag_snapshot
from Verify import verify
from convert import open_document
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes
from convert.adapters.Fusion.Native.Graph.GraphValues import MappingItems
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.BrepCodec.Journal.EmitJournal import EmitJournal
from convert.Formats.Fusion.BrepCodec.Journal.ReadJournal import ReadJournal
from convert.Formats.Fusion.DocumentCodec.Auxiliary.Snapshots.EmitSnapPart import EmitSnapPart
from convert.Formats.Fusion.DocumentCodec.BuildBodyPart import BuildBodyPart
from convert.Formats.Fusion.DocumentCodec.CheckDocSpec import CheckDocSpec
from convert.Formats.Fusion.DocumentCodec.Defaults.BaseDefaults import BaseDefaults
from convert.Formats.Fusion.DocumentCodec.Defaults.ExtrudeDefaults import ExtrudeDefaults
from convert.Formats.Fusion.DocumentCodec.Defaults.SketchDefaults import SketchDefaults
from convert.Formats.Fusion.DocumentCodec.Foundation.AddCollectMut import AddCollectMut
from convert.Formats.Fusion.DocumentCodec.Foundation.AddComputeMut import AddComputeMut
from convert.Formats.Fusion.DocumentCodec.Foundation.AddGeometryMut import AddGeometryMut
from convert.Formats.Fusion.DocumentCodec.Foundation.AddRootsMut import AddRootsMut
from convert.Formats.Fusion.DocumentCodec.Foundation.AddUnitsMut import AddUnitsMut
from convert.Formats.Fusion.DocumentCodec.Foundation.LinkCompMut import LinkCompMut
from convert.Formats.Fusion.DocumentCodec.Foundation.LinkRootsMut import LinkRootsMut
from convert.Formats.Fusion.DocumentCodec.Materials.BuildMatPart import BuildMatPart
from convert.Formats.Fusion.DocumentCodec.Model.CreateAuthor import CreateAuthor
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSnap import DocumentSnap
from convert.Formats.Fusion.DocumentCodec.PackDocument import PackDocument
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Design.AddParamMut import ExprText
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Design.AddPartMut import AddPartMut
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Vocabulary.FeatureDefaults import FeatureDefaults
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.DocumentCodec.Records.EmitDesign import EmitDesign


def draft_owned(spec):
    CheckDocSpec(spec)
    author = CreateAuthor(spec, str(uuid4()))
    author.Defaults.update(BaseDefaults())
    AddRootsMut(author)
    AddCollectMut(author, DirectOwned=True)
    for builder in (AddComputeMut, AddGeometryMut, AddUnitsMut, LinkCompMut, LinkRootsMut):
        builder(author)
    for defaults in (SketchDefaults, ExtrudeDefaults, FeatureDefaults):
        author.Defaults.update(defaults())
    AddPartMut(author)
    return author


def generate(request):
    spec = request.design_spec()
    author = draft_owned(spec)
    set_cylinder_mass(author, request)
    initial = EmitDesign(author)
    (body,) = BuildBodyPart(spec, initial)
    journal = ReadJournal(body.Payload)
    state = assemble_topology(request.cylinder(), journal.Stamp, journal.Header.IntWidth)
    curve_tag, operations, side = span_tags(initial, journal)
    snapshot, roots = tag_snapshot(state, curve_tag, operations, side)
    live = align_live_surface_roles(journal, request, curve_tag, operations)
    body = replace(body, Payload=EmitJournal(live))
    part = DocumentSnap(bind_snapshot(author, roots), snapshot)
    design = EmitDesign(author)
    return PackDocument(
        design,
        spec.Title,
        (body, *BuildMatPart(design), EmitSnapPart(part)),
        AssetProperties=(("documentName", spec.Title),),
    )


def verify_inventory(payload, request):
    model = ReadDocument(payload)
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    document = open_document(payload)
    table = graph.Resolve(context.Component.Fields["rParameterTable"])
    lookup = graph.Resolve(table.Fields["rParameterSearchByNameHelper"])
    expected = (
        ("rAlongDistance", "AlongDistance", "d1", ExprText(request.along_mm) + " mm"),
        ("rTaperAngle", "TaperAngle", "d2", "0.0 deg"),
        ("rAgainstDistance", "AgainstDistance", "d3", ExprText(request.against_mm) + " mm"),
        ("side2TaperAngle", "Side2TaperAngle", "d4", "0.0 deg"),
    )
    native = graph.ByClass("Parameter")
    inventory = {parameter.id: parameter for parameter in document.parameters}
    if (
        len(native) != len(expected)
        or len(inventory) != len(expected)
        or table.Fields["highWaterMark"] != len(expected)
        or context.Fragment.Fields["nextParamId"] != len(expected)
        or not all(parameter.Fields["isUserDefined"] is False for parameter in native)
    ):
        raise ValueError("Expected exactly four owned literals and no user parameters")
    name_rows = MappingItems(lookup.Fields["parameterMap"])
    name_targets = tuple((item.First, graph.Resolve(item.Second)) for item in name_rows)
    owned_rows = []
    binding_rows = []
    roles = {}
    for ordinal, (field, role, name, expression) in enumerate(expected, 1):
        binding = graph.Resolve(context.Extrude.Fields[field])
        parameter = graph.Resolve(binding.Fields["parameter"])
        portable = inventory[parameter.Identity]
        if (
            parameter.Fields["isUserDefined"] is not False
            or binding.Fields["rparamId"] != ordinal
            or parameter.Fields["creationIndex"] != ordinal
            or graph.Resolve(parameter.Fields["dcParameter"]) != binding
            or graph.Resolve(binding.Fields["rrOwnerFeature"]) != context.Extrude
            or graph.Resolve(binding.Fields["rParentFeature"]) != context.Extrude
            or portable.owner_id != context.Extrude.Identity
            or portable.name != name
            or portable.attributes["native_name"] != role
            or portable.expression.source != expression
            or portable.expression.parameter_ids
        ):
            raise ValueError(f"Native or neutral literal role disagrees: {role}")
        owned_rows.append((name, parameter))
        binding_rows.append(binding)
        roles[role] = {"name": name, "id": portable.id, "expression": expression}
    if (
        name_targets != tuple(owned_rows)
        or LinkedNodes(graph, table, "children") != tuple(parameter for _, parameter in owned_rows)
        or set(graph.ByClass("DcDoubleParameter")) != set(binding_rows)
    ):
        raise ValueError("Native parameter table, name lookup or binding inventory disagrees")
    return {"roles": roles, "user_parameter_count": 0}


def verify_direct_owned(payload, request):
    return {**verify(payload, request), **verify_inventory(payload, request)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("unused_destination", type=Path)
    args = parser.parse_args()
    if args.unused_destination.suffix.lower() != ".f3d":
        parser.error("Destination must use an F3D extension")
    try:
        raw = args.request.read_bytes()
        request = Request(**json.loads(raw))
        payload = generate(request)
        report = verify_direct_owned(payload, request)
        with args.unused_destination.open("xb") as destination:
            destination.write(payload)
    except (OSError, OverflowError, TypeError, ValueError) as error:
        parser.exit(1, f"Direct-owned source-free span generation refused: {error}\n")
    print(json.dumps({
        **report,
        "request_sha256": sha256(raw).hexdigest(),
        "candidate_sha256": sha256(payload).hexdigest(),
        "vendor_loadable": False,
        "application_usable": False,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
