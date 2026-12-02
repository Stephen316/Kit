"""Compose both source-owned headers for an unchanged ordinary saved line Boss."""

from dataclasses import dataclass
from math import isclose

from HeaderTail import FrameValues, HeaderBounds, KFrameTolerance
from convert.adapters.solidworks.Archive.Header.HeaderFields import KHeaderFields, KHeaderVersion
from convert.adapters.solidworks.Archive.Header.NativeHeader import NativeHeader
from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
from convert.adapters.solidworks.Archive.Header.WriteHeaderGraph import WriteHeadGraph
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.Lines.ReadLineLoop import ReadLineLoop
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from interchange.geometry.Models.Transform import KTransformIdentity

HEADER_ROOT = "Header2"
CONFIG_HEADER = "Contents/Config-0-ModelHeader"


@dataclass(frozen=True)
class SavedHeaderInput:
    source_config_header: ArchiveNode
    top_header: ArchiveNode
    bounds: HeaderBounds


@dataclass(frozen=True)
class GeneratedHeaders:
    configuration_owner: ArchiveNode
    top: bytes
    configuration: bytes


def line_boss_bounds(link, features, extrusion):
    profile = extrusion.ProfileValue
    frame = ReadPrismFrame(profile, link.ConfigValue.RootValue, features)
    if frame != KTransformIdentity or extrusion.ParentsValue != (profile,):
        raise ValueError("saved line Boss header requires its sole canonical Front profile")
    sketch = RequireNative(profile.FieldsValue.get("pd_f80"), "sgSketch")
    loop = ReadLineLoop(sketch, link)
    positions = [NativeRecord(point.FieldsValue["pos"]) for point in loop.PointsValue]
    xs, ys = (tuple(RequireScalar(point.get(axis)) for point in positions) for axis in ("x", "y"))
    depth = RequireScalar(extrusion.DepthValue.DepthValue.native_value)
    return HeaderBounds((min(xs), min(ys), 0.0), (max(xs), max(ys), depth))


def revision_owners(header, features, extrusion):
    records = RequireNative(header.FieldsValue.get("f20"), "suObList").FieldsValue["items"]
    expected = (*range(19), *range(21, 26),
                NativeNodeId(extrusion.ProfileValue), NativeNodeId(extrusion.NodeValue))
    if (type(records) is not tuple
            or tuple(RequireNative(row, "moLogs_c").FieldsValue["id"] for row in records) != expected
            or len(set(expected)) != len(expected)):
        raise ValueError("saved line Boss header has a foreign or incomplete revision roster")
    for record in records[-2:]:
        fields = record.FieldsValue
        if fields["name"] != ReadNativeName(features[fields["id"]]):
            raise ValueError("saved revision name differs from its actual authored feature")


def capture_header_input(archive, link):
    """Use the source's actual configuration root and separate outer header owner."""
    config = link.ConfigValue
    if config.VersionValue != KHeaderVersion or link.ConfigName != "Contents/Config-0":
        raise ValueError("saved part headers require linked version-19000 Config-0")
    top = ReadHeaderGraph(archive.require(HEADER_ROOT), KHeaderVersion)
    header = config.HeaderValue
    fields = header.FieldsValue
    identity = fields.get("header")
    if (not isinstance(identity, NativeHeader) or identity.ModelFiles or fields["f30"] is not None
            or identity.SelfFile.ConfigValue != "Default"):
        raise ValueError("saved line Boss headers require one standalone Default configuration")
    if WriteHeadGraph(top, KHeaderVersion) != WriteHeadGraph(header, KHeaderVersion):
        raise ValueError("saved standalone headers disagree before generation")
    features = IndexFeatures(link)
    (boss,) = (node for node in features.values() if node.ClassValue.NameValue == "moExtrusion_c")
    extrusion = ReadExtrude(link, boss, features)
    revision_owners(header, features, extrusion)
    return SavedHeaderInput(header, top, line_boss_bounds(link, features, extrusion))


def generate_header(owner, box):
    """Reallocate the standalone header map while preserving known saved field values."""
    source = owner.FieldsValue
    original = source["bbox"]
    if (type(original) is not tuple or len(original) != len(box)
            or not all(isclose(supplied, derived, rel_tol=0.0, abs_tol=KFrameTolerance)
                       for supplied, derived in zip(original, box, strict=True))):
        raise ValueError("saved header extent disagrees with the linked line Boss")
    fields = {name: source[name] for name, _ in KHeaderFields}
    fields["bbox"] = box
    return ArchiveNode(owner.ClassValue, fields)


def generate_saved_headers(state):
    """Produce linked immutable stream bytes from a typed recipe, without an archive input."""
    box = FrameValues(state.bounds)
    config = generate_header(state.source_config_header, box)
    top = generate_header(state.top_header, box)
    return GeneratedHeaders(config, WriteHeadGraph(top, KHeaderVersion), WriteHeadGraph(config, KHeaderVersion))
