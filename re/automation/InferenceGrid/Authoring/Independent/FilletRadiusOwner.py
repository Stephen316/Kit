# SPDX-License-Identifier: MIT
"""Read the live default radius under a bounded constant fillet's radius list."""

from hashlib import sha256
from math import isfinite
from pathlib import Path
from struct import error as StructError, unpack_from

from OperationFields import ReadBytes, Require


def ReadRadius(data, radial, start, stop, stream):
    from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
    from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative

    radial = RequireNative(radial, "moDisplayRadialDim_c")
    row, = NativeRows(radial.FieldsValue.get("f850"))
    handle = RequireNative(row.get("o"), "moFeatureDimHandle_c")
    dimension = RequireNative(handle.FieldsValue.get("ff0"), "ThreeDRadiusDim_c")
    parameter = RequireNative(dimension.FieldsValue.get("f28"), "moLengthParameter_c")
    Require(handle.FieldsValue.get("fe8") is None and handle.FieldsValue.get("f100") is None
            and radial.FieldsValue["n850"] == 1
            and dimension.FieldsValue.get("f68") == parameter.FieldsValue.get("f68") == 0
            and start < radial.StartOffset < handle.StartOffset < dimension.StartOffset < parameter.StartOffset
            < parameter.EndOffset <= dimension.EndOffset <= handle.EndOffset <= radial.EndOffset < stop,
            "fillet radius does not own one live local dimension")
    offset = parameter.EndOffset - 9
    radius = RequireScalar(parameter.FieldsValue.get("f58"))
    dimension_id = dimension.FieldsValue.get("f50")
    Require(parameter.StartOffset < offset and data[offset + 8] == 0
            and unpack_from("<d", data, offset)[0] == radius and radius > 0 and isfinite(radius * 1000)
            and type(dimension_id) is int and dimension_id >= 0,
            "fillet live radius bytes or dimension identity disagree")
    return dict(metres=radius, millimetres=radius * 1000, dimension_id=dimension_id,
                parameter_name=ReadNativeName(parameter), display_cache_m=RequireScalar(radial.FieldsValue["fad0"]),
                provenance=dict(stream=stream, owner_slot="f868.items.o.f08.f850.o.ff0.f28",
                                field="f58", offset=offset, length=8, encoding="f64le",
                                owners=[dict(record_class=node.ClassValue.NameValue, offset=node.StartOffset,
                                             end=node.EndOffset)
                                        for node in (radial, handle, dimension, parameter)]))


def Extract(raw, owner_id):
    from FilletTangentPropagation import Context, LocalReader, TangentField
    from UpToPlaneEnd import GENERATION, STREAM
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
    from convert.adapters.solidworks.Container.Archive import ContainerMo, KClassRefKind, KDefinitionKind, ReadTag
    from convert.adapters.solidworks.Container.Format import KitResolvedStream
    from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
    from convert.adapters.solidworks.Core.Native import DecodeNative, ParseClasses
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName

    Require(type(owner_id) is int and owner_id > 0, "invalid constant fillet owner")
    archive = SldprtArchive.from_bytes(raw)
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported SOLIDWORKS archive generation")
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    feature, = [f for f in model.features if f.object_id == owner_id and f.class_name == "Fillet_c"]
    start, stop = feature.native_offset, feature.native_end
    Require(model.active_configuration_id == 0 and feature.kind == "Fillet" and feature.native_stream == STREAM
            and type(start) is int and type(stop) is int and 0 < start < stop <= len(data)
            and stop - start <= 1024 * 1024, "outside the local constant fillet scope")
    classes = ParseClasses(data)
    root, = [c.offset for c in classes if c.name == "Fillet_c" and c.offset + 6 + len(c.name) == start]
    boss, prefix = Context(archive, data, root, stop)
    Require(NativeNodeId(boss) == owner_id and ReadNativeName(boss) == feature.name,
            "typed fillet base differs from the requested owner")
    radius_object, = [c.offset for c in classes if c.name == "edgeRadiusObject_c" and boss.EndOffset < c.offset < stop]
    radius_tag = ReadTag(data, radius_object)
    list_start = radius_object - 4
    list_tag = ReadTag(data, list_start)
    list_index = prefix.MapValue.ClassLookup.get(RuntimeClass("suObList", 1))
    Require(boss.EndOffset <= list_start - 2
            and (radius_tag.kind, radius_tag.schema, radius_tag.class_name) == (KDefinitionKind, 1, "edgeRadiusObject_c")
            and (list_tag.kind, list_tag.size, list_tag.index) == (KClassRefKind, 2, list_index)
            and unpack_from("<H", data, list_start + 2)[0] == 1
            and data[list_start - 2:list_start] == b"\0\0",
            "fillet does not have one local radius-list item after its empty legacy radius")
    radial_start = radius_object + radius_tag.size
    radial = ReadNodeMut(LocalReader(data, radial_start, stop, prefix))
    Require(radial is not None and radial.StartOffset == radial_start, "radius object does not own its radial display")
    face, = [c.offset for c in classes if c.name == "moCompFace_c" and radial.EndOffset < c.offset < stop]
    tangent = TangentField(data, radial.EndOffset, face, prefix)
    edge_tag = ReadTag(data, radial.EndOffset)
    list_stop = tangent["preceding_list_offset"] - 1
    Require(edge_tag.kind == KClassRefKind and not edge_tag.wide and radial.EndOffset < list_stop
            and data[list_stop] == 1 and unpack_from("<i", data, list_stop - 4)[0] == 0,
            "out-of-scope edge radius object tail")
    radius = ReadRadius(data, radial, radius_object, list_stop, STREAM)
    radius["provenance"].update(feature_offset=root, feature_end=stop, list_offset=list_start, list_end=list_stop,
                                wrapper_class="edgeRadiusObject_c", wrapper_offset=radius_object)
    return dict(owner_id=owner_id, owner_name=feature.name, radius=radius,
                tangent_propagation=tangent, native_edge_correspondence="not_established")


def Project(path, source_sha256, owner_id):
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  publication=False, native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working fillet source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working fillet source changed during decode")
        return dict(result, status="provisional_radius", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError, IndexError, OverflowError) as error:
        return dict(result, reason=str(error)[:240])


def BindWorking(doc,observations):
    from dataclasses import replace
    from interchange.Core.Common import FreezeMapping
    updates={}
    steps=[]
    for step in doc.feature_timeline:
        entry=observations.get(step.id,{})
        if entry.get("status")=="provisional_radius":
            try:
                radius=entry["fields"]["radius"]
                param,=[p for p in doc.parameters if p.owner_id==step.id and p.name==radius["parameter_name"]]
                Require(entry["source"]==doc.source.sha256 and param.id in step.parameter_ids and
                        param.role.value=="driving" and param.expression is None and param.value.unit=="mm" and
                        param.attributes["dimension_kind"]=="radius" and param.attributes["native_unit"]=="m" and
                        param.value==step.definition.radius and not step.definition.variable_radius_parameter_ids and
                        param.value.value==step.attributes["radius_mm"] and param.id not in updates,
                        "unresolved constant fillet parameter")
                entry["displayed_mm"]=param.value.value
                entry["parameter"]=param.id
                value=replace(param.value,value=radius["millimetres"])
                attributes=FreezeMapping(dict(param.attributes,native_value=radius["metres"],
                    original_native_value=param.attributes["native_value"],research_radius_provenance=radius["provenance"]))
                changed=replace(param,value=value,attributes=attributes)
                step=replace(step,definition=replace(step.definition,radius=value),
                             attributes=FreezeMapping(dict(step.attributes,radius_mm=value.value)))
                updates[param.id]=changed
            except (TypeError,KeyError,AttributeError,ValueError) as exc:
                observations[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
        steps.append(step)
    return replace(doc,feature_timeline=tuple(steps),parameters=tuple(updates.get(p.id,p) for p in doc.parameters))
