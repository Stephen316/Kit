from collections.abc import Mapping

from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
from convert.adapters.solidworks.Core.TypedResolved.ExtrudeOwner import ExtrudeOwner
from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import (
    ReadPrismFrame,
)
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.Lines.ReadLineLoop import (
    ReadLineLoop,
)
from convert.adapters.solidworks.Core.TypedResolved.Lines.LineLoop import LineLoop
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from convert.adapters.solidworks.Core.TypedResolved.SavedBody.ReadSavedBlindBody import (
    ReadSavedAtom,
)
from interchange.geometry.Models.Transform import KTransformIdentity

# the saved writer has a complete grammar for this one ordered native feature roster
KRootClasses = (
    "moCommentsFolder_c",
    "moFavoriteFolder_c",
    "moHistoryFolder_c",
    "moSelectionSetFolder_c",
    "moSensorFolder_c",
    "moDocsFolder_c",
    "moDetailCabinet_c",
    "moSurfaceBodyFolder_c",
    "moSolidBodyFolder_c",
    "moEnvFolder_c",
    "moInkMarkupFolder_c",
    "moEqnFolder_c",
    "moMaterialFolder_c",
    "moRefPlane_c",
    "moRefPlane_c",
    "moRefPlane_c",
    "moOriginProfileFeature_c",
    "moProfileFeature_c",
    "moExtrusion_c",
)


# linked graph owners can authorize emission only when the complete ordinary schema finished
def CheckComplete(ReportValue: Mapping[str, object]) -> None:
    if (
        not ReportValue.get("completed")
        or ReportValue.get("missing_schemas")
        or ReportValue.get("provisional_schemas")
    ):
        raise ValueError("the saved part requires a complete typed graph")


# actual sketch and atom ownership support header extent and resolved distance from one source
def ReadSavedPrism(LinkValue: NativeLink) -> tuple[ExtrudeOwner, LineLoop]:
    Resolved = LinkValue.ResolvedValue
    CheckComplete(Resolved.ReportValue)
    CheckComplete(LinkValue.ConfigValue.ReportValue)
    RootsValue = Resolved.RootsValue
    if (
        Resolved.VersionValue != 19000
        or Resolved.ContextValue
        != {"model_compressed_stream": 1, "model_is_part": 1, "cmgr_f658": 1}
        or Resolved.MapBase != LinkValue.ConfigValue.MapValue.CounterValue
        or tuple(
            (
                RootValue.ClassValue.NameValue
                if isinstance(RootValue, ArchiveNode)
                else None
            )
            for RootValue in RootsValue
        )
        != KRootClasses
    ):
        raise ValueError("saved source exceeds one ordinary Front straight-line Boss")
    Features = IndexFeatures(LinkValue)
    Profile = RequireNative(RootsValue[-2], "moProfileFeature_c")
    BossValue = RequireNative(RootsValue[-1], "moExtrusion_c")
    Extrusion = ReadExtrude(LinkValue, BossValue, Features)
    FrameValue = ReadPrismFrame(Profile, LinkValue.ConfigValue.RootValue, Features)
    if (
        Extrusion.ProfileValue is not Profile
        or Extrusion.ParentsValue != (Profile,)
        or FrameValue != KTransformIdentity
    ):
        raise ValueError("saved blind Boss requires its actual canonical Front profile")
    AtomValue = ReadSavedAtom(LinkValue, BossValue)
    if BossValue.FieldsValue.get("f498") != [{"v": AtomValue.FieldsValue["f140"]}]:
        raise ValueError("saved blind Boss does not own its configured atom mark")
    return Extrusion, ReadLineLoop(
        RequireNative(Profile.FieldsValue.get("pd_f80"), "sgSketch"), LinkValue
    )


# the emitted distance must come from the actual typed driving parameter in native units
def ReadSavedDepth(LinkValue: NativeLink) -> float:
    Extrusion, _ = ReadSavedPrism(LinkValue)
    DepthValue = Extrusion.DepthValue.Parameter.FieldsValue["f58"]
    if type(DepthValue) is not float or RequireScalar(DepthValue) <= 0.0:
        raise ValueError("the saved blind Boss requires a finite driving depth")
    return DepthValue
