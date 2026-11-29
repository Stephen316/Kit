from dataclasses import replace as Replace
from struct import error as StructError

from convert.adapters.solidworks.Config.CutConfig import CutConfig, ReadCutConfig
from convert.adapters.solidworks.Config.CutEquation import CutEquation, EquationDim
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import ArchiveError
from convert.adapters.solidworks.Core.BossProjection import AttachRectBoss
from convert.adapters.solidworks.Core.OrdinaryRead import AttachRectPlane
from convert.adapters.solidworks.Core.Cut.CutOpProjection import AttachCutOp
from convert.adapters.solidworks.Core.Cut.CutRuleSource import CutRuleSource
from convert.adapters.solidworks.Core.Cut.CutSource import CutSource
from convert.adapters.solidworks.Core.Native import (
    NativeEquation,
    NativeFeature,
    NativeModel,
)
from convert.adapters.solidworks.Resolved.Cut.CutLinks import (
    KCutListCount,
    CutLinks,
    ReadCutLinks,
)
from convert.adapters.solidworks.Resolved.Cut.CutProof import ReadCutProof
from convert.adapters.solidworks.Resolved.Cut.LinkedProfile import LinkedProfile


# equation provenance keeps the exact stored slot of each ordered term
def BuildCutEq(Equation: CutEquation, StreamName: str, ConfigId: int) -> NativeEquation:
    _, _, Expression = Equation.SourceText.partition(" = ")
    return NativeEquation(
        source=Equation.SourceText,
        lhs=Equation.Target.LabelValue[1:-1],
        rhs=Expression,
        references=(
            Equation.OuterTerm.LabelValue[1:-1],
            Equation.InnerTerm.LabelValue[1:-1],
        ),
        native_offset=Equation.TextStart,
        native_length=Equation.TextEnd - Equation.TextStart,
        configuration_id=ConfigId,
        native_stream=StreamName,
        archive_spans=(
            (Equation.Target.SlotOffset, 4, "equation-target-slot"),
            (Equation.OuterTerm.SlotOffset, 4, "equation-outer-slot"),
            (Equation.InnerTerm.SlotOffset, 4, "equation-inner-slot"),
        ),
    )


# authored length values retain the established parameter ids through the native feature
def UpdateEqOwner(
    Features: tuple[NativeFeature, ...],
    Profile: LinkedProfile,
    Terms: tuple[EquationDim, ...],
    Config: CutConfig,
    StreamName: str,
) -> tuple[NativeFeature, NativeFeature] | None:
    Matches = tuple(
        Feature
        for Feature in Features
        if (Feature.object_id, Feature.name) == (Profile.FeatureId, Profile.NameValue)
    )
    if len(Matches) != 1:
        return None
    (Owner,) = Matches
    Values = {
        TermValue.ParamName: (
            TermValue.Metres,
            Config.Sketches[TermValue.SketchIndex]
            .SketchData.Members.Distances[TermValue.DimensionSlot]
            .ScalarOffset,
        )
        for TermValue in Terms
    }
    Dimensions = tuple(
        Dimension for Dimension in Owner.dimensions if Dimension.name in Values
    )
    if (
        len(Dimensions) != len(Values)
        or {Value.name for Value in Dimensions} != Values.keys()
    ):
        return None
    if any(Dimension.kind != "length" for Dimension in Dimensions):
        return None
    Updated = Replace(
        Owner,
        dimensions=tuple(
            (
                Replace(
                    Dimension,
                    value_mm=Values[Dimension.name][0] * 1000,
                    native_value=Values[Dimension.name][0],
                    native_offset=Values[Dimension.name][1],
                    native_stream=StreamName,
                    native_role="native",
                )
                if Dimension.name in Values
                else Dimension
            )
            for Dimension in Owner.dimensions
        ),
    )
    return Owner, Updated


# the typed assignments must agree with the resolved feature and parameter identities
def AttachCutEqs(
    Model: NativeModel, Config: CutConfig, Links: CutLinks, StreamName: str
) -> NativeModel:
    First, Second = Config.Equations
    Outer = UpdateEqOwner(
        Model.features,
        Links.Rectangle,
        (First.OuterTerm, Second.OuterTerm),
        Config,
        StreamName,
    )
    Inner = UpdateEqOwner(
        Model.features,
        Links.CutProfile,
        (First.Target, First.InnerTerm, Second.Target, Second.InnerTerm),
        Config,
        StreamName,
    )
    if Outer is None or Inner is None or Model.active_configuration_id is None:
        return Model
    Owners = {Source.object_id: Updated for Source, Updated in (Outer, Inner)}
    Equations = tuple(
        BuildCutEq(Equation, StreamName, Model.active_configuration_id)
        for Equation in Config.Equations
    )
    return Replace(
        Model,
        features=tuple(
            Owners.get(Feature.object_id, Feature) for Feature in Model.features
        ),
        sketches=tuple(
            (
                Replace(Sketch, dimensions=Owners[Sketch.object_id].dimensions)
                if Sketch.object_id in Owners
                else Sketch
            )
            for Sketch in Model.sketches
        ),
        equations=Equations,
    )


# other schema families keep their existing equation reader when this archive shape fails
def ReadCutArchive(
    Model: NativeModel,
    ConfigBlob: bytes,
    Resolved: bytes,
    Generation: int | None,
    StreamName: str,
    ResolvedStream: str,
) -> NativeModel:
    if (
        Generation != KConfigGen
        or int.from_bytes(Resolved[4:6], "little") != KCutListCount
    ):
        return Model
    try:
        Config = ReadCutConfig(ConfigBlob, Generation)
        Links = ReadCutLinks(Resolved, Config)
    except (ArchiveError, StructError):
        return Model
    EquationModel = AttachCutEqs(Model, Config, Links, StreamName)
    RectModel = AttachRectPlane(EquationModel, Links.RectPart, StreamName)
    Result = AttachRectBoss(RectModel, Links.RectPart)
    try:
        Proof = ReadCutProof(Links, Config)
    except (ArchiveError, StructError):
        return Result
    Operation = AttachCutOp(Result, Proof)
    SketchValue = Config.Sketches.get(Links.CutProfile.SketchIndex)
    if Operation is Result or SketchValue is None:
        return Operation
    Rules = CutRuleSource(
        SketchValue.SketchData,
        Links.CutProfile.FeatureId,
        Links.RectPart.Origin,
        Config.Equations,
        Links.Rectangle.FeatureId,
        StreamName,
        ResolvedStream,
    )
    return Replace(
        Operation,
        cut_source=CutSource(
            Proof.Support,
            Links.BossValue["native_feature_id"],
            Proof.Operation["native_feature_id"],
            Rules,
        ),
    )
