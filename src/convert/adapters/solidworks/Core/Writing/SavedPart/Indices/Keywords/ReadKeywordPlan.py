from collections.abc import Mapping

from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from convert.adapters.solidworks.Core.TypedResolved.SavedBody.ReadOutputAtom import (
    ReadOutputAtom,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Keywords.KeywordPlan import (
    KeywordPlan,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Keywords.ReadIndexDepth import (
    ReadIndexDepth,
)


# indices bind the closed sketch the blind boss and the persistent driving dimension by their typed owners
def ReadKeywordPlan(
    LinkValue: NativeLink, Features: Mapping[int, ArchiveNode]
) -> tuple[KeywordPlan, ArchiveNode]:
    Roots = LinkValue.ResolvedValue.RootsValue
    if len(Roots) < 2:
        raise ValueError("the saved indices lack their sketch and Boss")
    Profile = RequireNative(Roots[-2], "moProfileFeature_c")
    BossValue = RequireNative(Roots[-1], "moExtrusion_c")
    Owner = ReadExtrude(LinkValue, BossValue, Features)
    Depth = Owner.DepthValue
    NativeDepth = Depth.DepthValue.native_value
    DepthId = Depth.Dimension.FieldsValue.get("f50")
    BossId = NativeNodeId(BossValue)
    AtomValue = ReadOutputAtom(BossValue)
    if (
        Owner.ParentsValue != (Profile,)
        or Owner.ProfileValue is not Profile
        or type(NativeDepth) is not float
        or type(DepthId) is not int
        or not any(
            Entry.EntryValue is AtomValue
            for Entry in LinkValue.ConfigValue.MapValue.EntriesValue
        )
        or (AtomValue.FieldsValue.get("f12c"), AtomValue.FieldsValue.get("f130"))
        != (BossId, BossId)
    ):
        raise ValueError(
            "the saved indices lack the actual profile, depth or body owner"
        )
    return (
        KeywordPlan(
            (ReadNativeName(Profile), NativeNodeId(Profile)),
            (ReadNativeName(BossValue), BossId),
            (Depth.DepthValue.name, DepthId),
            ReadIndexDepth(LinkValue, NativeDepth),
        ),
        AtomValue,
    )
