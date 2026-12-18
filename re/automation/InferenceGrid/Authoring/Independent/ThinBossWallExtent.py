# SPDX-License-Identifier: MIT
"""Read exact wall and extent fields owned by a bounded native thin boss."""

from hashlib import sha256
from math import hypot, isfinite
from pathlib import Path
from struct import Struct, error as StructError, unpack_from

from OperationFields import ReadBytes, Require


THIN_WORDS = Struct("<iddi")
END_HEAD = Struct("<HiiiHii")


def Span(stream, slot, node, field, offset, length, encoding):
    Require(node.StartOffset < offset < offset + length <= node.EndOffset,
            "thin scalar is outside its typed object")
    return dict(stream=stream, owner_slot=slot, record_class=node.ClassValue.NameValue,
                record_offset=node.StartOffset, record_end=node.EndOffset, field=field,
                offset=offset, length=length, encoding=encoding)


def Scalar(data, stream, slot, owner, display, handle, dimension, parameter):
    from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName

    Require(owner.StartOffset < display.StartOffset < handle.StartOffset < dimension.StartOffset
            < parameter.StartOffset < parameter.EndOffset <= dimension.EndOffset <= handle.EndOffset
            <= display.EndOffset < owner.EndOffset, "thin dimension is outside its exact local owner")
    offset = parameter.EndOffset - 9
    provenance = Span(stream, slot, parameter, "f58", offset, 8, "f64le")
    metres = RequireScalar(parameter.FieldsValue.get("f58"))
    Require(parameter.FieldsValue.get("f68") == data[offset + 8] == 0
            and unpack_from("<d", data, offset)[0] == metres and isfinite(metres * 1000),
            "thin live scalar disagrees with its serialized length parameter")
    return dict(metres=metres, millimetres=metres * 1000, dimension_id=dimension.FieldsValue["f50"],
                parameter_name=ReadNativeName(parameter), provenance=provenance)


def Bind(source, data):
    from convert.adapters.solidworks.Container.Archive import ReadTag
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId

    stream = source.LinkValue.StreamName
    boss = source.FeatureValue
    thin, ends = (boss.FieldsValue[field] for field in ("f868", "f818"))
    Require(boss.StartOffset < ends.StartOffset < ends.EndOffset <= thin.StartOffset
            < thin.EndOffset <= boss.EndOffset <= len(data), "thin and axial specs escape their feature")
    first, second = source.FirstWall, source.SecondWall
    Require(first.DisplayValue.EndOffset == second.DisplayValue.StartOffset,
            "thin wall displays are not the two consecutive local slots")
    first_wall, second_wall = (
        Scalar(data, stream, wall.SlotValue, thin, wall.DisplayValue, wall.HandleValue,
               wall.DimensionValue, wall.ParameterValue)
        for wall in (first, second)
    )
    mode_start = second.DisplayValue.EndOffset
    mode = Span(stream, "f868", thin, "f28", mode_start + THIN_WORDS.size - 4, 4, "i32le")
    Require(THIN_WORDS.unpack_from(data, mode_start)
            == (*(thin.FieldsValue[field] for field in ("f2c", "f30", "f38")), source.WallMode),
            "thin signed wall mode disagrees with its serialized specification")
    header = ends.StartOffset + ReadTag(data, ends.StartOffset).size
    reverse = Span(stream, "f818", ends, "f8c", header + 10, 4, "i32le")
    Require(END_HEAD.unpack_from(data, header) == (0, 1, 0, int(source.AxialReversed), 0, 0, 0)
            and ends.FieldsValue.get("f20") is None,
            "thin axial direction is outside the single blind extent")
    depth = source.DepthValue
    axial_depth = Scalar(data, stream, "f818.f18", ends, depth.DisplayValue, depth.HandleValue,
                         depth.Dimension, depth.Parameter)
    width = first_wall["millimetres"]
    wall_sides = ((-width, 0.0), (0.0, width), (-width / 2, width / 2))
    length = axial_depth["millimetres"]
    frame = source.FrameValue
    line = source.LineValue.GeometryValue
    x, y = line.end.x - line.start.x, line.end.y - line.start.y
    line_length = hypot(x, y)
    Require(line_length > 0 and isfinite(line_length), "thin wall requires a finite directed line")
    axes = tuple(zip(*(tuple(getattr(axis, component) for component in ("x", "y", "z"))
                       for axis in (frame.origin, frame.x_axis, frame.y_axis, frame.z_axis))))
    start = [o + a * line.start.x + b * line.start.y for o, a, b, _ in axes]
    stop = [o + a * line.end.x + b * line.end.y for o, a, b, _ in axes]
    left = [(-y * a + x * b) / line_length for _, a, b, _ in axes]
    return dict(owner_id=NativeNodeId(boss), profile_id=NativeNodeId(source.ProfileValue),
                first_wall=dict(first_wall, display_cache_metres=first.CachedMetres),
                second_wall=dict(second_wall, display_cache_metres=second.CachedMetres,
                                 activity="unestablished", independent_edit="unestablished"),
                wall_mode=source.WallMode, wall_interval_mm=list(wall_sides[source.WallMode]),
                wall_mode_provenance=mode, start_world_mm=start, end_world_mm=stop, wall_axis_world=left,
                axial_depth=axial_depth, axial_normal_world=[n for _, _, _, n in axes],
                axial_reverse=source.AxialReversed, axial_reverse_provenance=reverse,
                axial_interval_mm=[-length, 0.0] if source.AxialReversed else [0.0, length])


def Extract(raw, owner_id):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
    from convert.adapters.solidworks.Core.Native import DecodeNative
    from convert.adapters.solidworks.Core.Thin.ReadThinSource import ReadThinSource
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from UpToPlaneEnd import STREAM

    Require(type(owner_id) is int and owner_id > 0, "invalid thin feature owner id")
    archive = SldprtArchive.from_bytes(raw)
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    features = [f for f in model.features if f.object_id == owner_id and f.class_name == "moExtruThin_c"]
    Require(model.active_configuration_id == 0 and len(features) == 1,
            "no unique thin boss owner in active Config-0")
    source = ReadThinSource(archive, model.active_configuration_id)
    feature, = features
    Require(source.LinkValue.StreamName == STREAM and NativeNodeId(source.FeatureValue) == owner_id
            and feature.native_stream == STREAM
            and type(feature.native_offset) is int and type(feature.native_end) is int
            and source.FeatureValue.StartOffset <= feature.native_offset < source.FeatureValue.EndOffset
            <= feature.native_end <= len(data), "thin public feature differs from typed owner")
    return Bind(source, data)


def Project(path, source_sha256, owner_id):
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  publication=False, native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working thin source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working thin source changed during decode")
        return dict(result, status="provisional", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError, IndexError, OverflowError) as error:
        return dict(result, reason=str(error)[:240])


def Attach(doc,source,pin):
    from dataclasses import replace
    from interchange.Core.Common import FreezeMapping
    outcomes={}
    steps=[]
    key="solidworks.research_thin_extent"
    for step in doc.feature_timeline:
        attrs=step.attributes
        if type(step.definition).__name__=="ThinExtrude" and not step.suppressed:
            try:
                pair=Project(source,pin,attrs["native_object_id"])
                Require(pair["status"]=="provisional",pair.get("reason","thin wall unavailable"))
                values=pair["fields"]
                definition=step.definition
                Require(key not in attrs and doc.source.sha256==pin and values["profile_id"]==attrs["profile_native_id"]
                        and values["wall_mode"]==definition.wall_mode and values["axial_reverse"] is definition.axial_reversed,
                        "thin feature identity differs")
                for name,identity in (("axial_depth",definition.depth_parameter_id),
                                      ("first_wall",definition.first_wall_parameter_id),
                                      ("second_wall",definition.second_wall_parameter_id)):
                    parameter,=[v for v in doc.parameters if v.id==identity]
                    scalar=values[name]
                    span,=parameter.provenance.spans
                    proof=scalar["provenance"]
                    Require(parameter.owner_id==step.id and parameter.attributes["native_dimension_id"]==scalar["dimension_id"]
                            and parameter.attributes["native_value"]==scalar["metres"]
                            and parameter.value.unit=="mm" and parameter.value.value==scalar["millimetres"]
                            and span.stream==proof["stream"] and span.offset<=proof["offset"]
                            and proof["offset"]+8<=span.offset+span.length,"typed thin parameter differs: "+name)
                pair["original_length_mm"]=attrs.get("length_mm")
                step=replace(step,attributes=FreezeMapping({**attrs,key:pair,"length_mm":values["axial_depth"]["millimetres"]}))
                outcomes[step.id]=pair
            except (TypeError,KeyError,AttributeError,ImportError,RuntimeError,ValueError,OSError) as exc:
                outcomes[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
        steps.append(step)
    return replace(doc,feature_timeline=tuple(steps)),outcomes
