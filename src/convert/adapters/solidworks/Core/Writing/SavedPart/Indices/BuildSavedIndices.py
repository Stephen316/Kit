from convert.adapters.solidworks.Archive.ContentBody.ReadFolders import (
    KBodyFolderStream,
)
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Format import KFeaturesStream, KeywordsStream
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.BuildContent import (
    BuildContent,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.ReadContent import (
    ReadContent,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Features.BuildFeatureIdx import (
    BuildFeatureIdx,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Features.ReadIndexIdent import (
    ReadIndexIdent,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Keywords.BuildKeywordIdx import (
    BuildKeywordIdx,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Keywords.ReadKeywordPlan import (
    ReadKeywordPlan,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.ReadIndexXml import (
    CheckIndexXml,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.SavedIndices import (
    SavedIndices,
)


# the unchanged saved part may emit only fully classified indices owned by the linked model
def BuildIndices(Archive: SldprtArchive, LinkValue: NativeLink) -> SavedIndices:
    if LinkValue.ConfigValue.VersionValue != 19000 or not LinkValue.SavedSource:
        raise ValueError(
            "saved part indices require the complete version-19000 source graph"
        )
    SavedFeatures = Archive.require(KFeaturesStream)
    PartValue = ReadIndexIdent(SavedFeatures, LinkValue)
    Features = IndexFeatures(LinkValue)
    PlanValue, AtomValue = ReadKeywordPlan(LinkValue, Features)
    Content = ReadContent(
        Archive.require(KBodyFolderStream), PartValue, AtomValue, PlanValue.BossValue[0]
    )
    FeatureIndex = BuildFeatureIdx(PartValue)
    Keywords = BuildKeywordIdx(PartValue, Content, PlanValue, Features)
    SavedKeywords = Archive.require(KeywordsStream)
    if not SavedKeywords.startswith(b"\x86"):
        raise ValueError("the saved keyword index lacks its native tag")
    CheckIndexXml(SavedFeatures, FeatureIndex, "feature")
    CheckIndexXml(SavedKeywords[1:], Keywords[1:], "keyword")
    return SavedIndices(
        {
            KFeaturesStream: FeatureIndex,
            KeywordsStream: Keywords,
            KBodyFolderStream: BuildContent(PartValue, Content),
        },
        PartValue.PartPath,
        PlanValue.Depth,
        PlanValue.BossValue,
        PartValue.ConfigName,
    )


# the writer import keeps the saved part interface explicit across sibling codecs
BuildSavedIndices = BuildIndices
