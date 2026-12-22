# SPDX-License-Identifier: MIT
"""Read a midplane boss's authored total depth and derive symmetric extents."""

from hashlib import sha256
from pathlib import Path
from struct import error as StructError

from OperationFields import ReadBytes, Require


def ReadExtent(data, operation, feature, record, stream):
    from BossDirectionState import ReadDirections
    from BossTwoDirectionDepth import Depth
    from InferenceGrid.Authoring.Mirror.Decode import Items, Node
    from convert.adapters.solidworks.Container.Archive import ReadTag

    direction = ReadDirections(data, operation, feature, record.StartOffset, record.EndOffset, record)
    fields = Node(record, "moEndSpec_c")
    Require(direction["symmetric"] and not direction["both_directions"] and fields["f20"] is None
            and all(fields[key] is None for key in ("f138", "f90", "fc8", "fd0"))
            and all(fields[key] == 0 for key in ("fa0", "fb8", "fbc", "fc0", "fc4", "fb0", "fb4", "f12c", "f130"))
            and all(not Items(fields[key]) for key in ("f28", "f48", "fe0", "f100"))
            and Node(fields["f140"], "moFromEndSpec_c")["t"] == 0,
            "only an ordinary midplane end centered on its sketch plane is supported")
    total = Depth(record, data, "f18", stream)
    half_m = total["metres"] / 2
    half_mm = total["millimetres"] / 2
    Require(half_m > 0 and half_mm > 0, "midplane depth is too small to preserve a positive half extent")
    header = record.StartOffset + ReadTag(data, record.StartOffset).size
    control = direction["provenance"]
    return dict(total_depth=total, half_extent_m=half_m, half_extent_mm=half_mm,
                axial_interval_mm=[-half_mm, half_mm], reverse_direction=direction["reverse_direction"],
                end_condition=6, end_mode_provenance=dict(control, field="f0c", offset=header + 16),
                reverse_provenance=dict(control, field="f8c", offset=header + 10))


def Extract(raw, owner_id):
    from UpToPlaneEnd import STREAM
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ReadTag
    from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
    from convert.adapters.solidworks.Core.Native import DecodeNative
    from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
    from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
    from convert.adapters.solidworks.Core.TypedResolved.ReadParents import ReadParents
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative

    Require(type(owner_id) is int and owner_id > 0, "invalid midplane boss owner")
    archive = SldprtArchive.from_bytes(raw)
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    features = [f for f in model.features if f.object_id == owner_id and f.class_name == "moExtrusion_c"]
    operations = [op for op in model.operations if op.object_id == owner_id]
    Require(len(features) == 1, f"midplane owner {owner_id} requires exactly one moExtrusion_c feature; found {len(features)}")
    Require(len(operations) == 1, f"midplane owner {owner_id} requires exactly one operation; found {len(operations)}")
    feature, = features
    operation, = operations
    Require(model.active_configuration_id == 0 and operation.kind == "join"
            and (operation.family_code, operation.operation_code) == (320, 0)
            and operation.schema_code in (64, 192) and operation.termination_code == 6
            and operation.profile_id in operation.dependencies
            and feature.native_stream == operation.native_stream == STREAM,
            "outside source-owned midplane boss scope")
    link = ReadNativeLink(archive, model.active_configuration_id, ReadSource=True)
    Require(link.StreamName == STREAM and all(report.get("completed") and not report.get("missing_schemas")
            and not report.get("provisional_schemas") for report in
            (link.ConfigValue.ReportValue, link.ResolvedValue.ReportValue)),
            "midplane extent requires a complete typed source graph")
    nodes = IndexFeatures(link)
    boss = RequireNative(nodes[owner_id], "moExtrusion_c")
    Require(ReadNativeName(boss) == feature.name == operation.name
            and boss.StartOffset + ReadTag(data, boss.StartOffset).size == feature.native_offset
            and boss.EndOffset <= feature.native_end, "midplane feature does not bind to its typed root")
    parents = ReadParents(boss)
    Require(len(parents) == 1, f"midplane owner {owner_id} requires exactly one profile parent; found {len(parents)}")
    profile, = parents
    profile = RequireNative(profile, "moProfileFeature_c")
    profile_id = NativeNodeId(profile)
    Require(profile_id == operation.profile_id and profile is nodes[profile_id],
            "midplane profile does not bind to its local root")
    record = RequireNative(boss.FieldsValue.get("f818"), "moEndSpec_c")
    Require(feature.native_offset < record.StartOffset < record.EndOffset <= boss.EndOffset,
            "midplane specification escapes its typed root")
    extent = ReadExtent(data, operation, feature, record, STREAM)
    frame = ReadPrismFrame(profile, link.ConfigValue.RootValue, nodes, FrontOnly=False)
    origin = [frame.origin.x, frame.origin.y, frame.origin.z]
    normal = [frame.z_axis.x, frame.z_axis.y, frame.z_axis.z]
    caps = [[coordinate + distance * component for coordinate, component in zip(origin, normal, strict=True)]
            for distance in extent["axial_interval_mm"]]
    return dict(extent, owner_id=owner_id, owner_name=feature.name,
                profile_id=profile_id, profile_name=ReadNativeName(profile),
                profile_origin_mm=origin, profile_normal_world=normal, cap_axis_points_mm=caps,
                profile_provenance=dict(stream=STREAM, record_class="moProfileFeature_c",
                                        offset=profile.StartOffset, end=profile.EndOffset,
                                        frame_slot="pd_f78/pd_ff0"))


def Project(path, source_sha256, owner_id):
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  publication=False, native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working midplane source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working midplane source changed during decode")
        return dict(result, status="provisional", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError, IndexError, OverflowError) as error:
        return dict(result, reason=str(error)[:240])
