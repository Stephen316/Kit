# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from dataclasses import replace as ReplaceValue

from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Native import NativeModel
from convert.adapters.solidworks.Core.TypedResolved.BindAnnBoss import BindAnnBoss
from convert.adapters.solidworks.Core.TypedResolved.BindAnnCentre import BindAnnCentre
from convert.adapters.solidworks.Core.TypedResolved.ExtrudeOwner import ExtrudeOwner
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeSpan import NativeNodeSpan
from convert.adapters.solidworks.Core.TypedResolved.ReadAnnChains import (
    IsSameMeasure,
    ReadAnnChains,
)
from convert.adapters.solidworks.Core.TypedResolved.ReadAnnTargets import ReadAnnTargets
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from convert.adapters.solidworks.Core.TypedResolved.TypedProvenance import (
    TypedProvenance,
)
from interchange.Core.Common import FreezeMapping
from interchange.Records.RecordParameter import Parameter
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from interchange.geometry.Models.Sketch import (
    ConstraintRef,
    Sketch,
    SketchEntity,
    SketchRelation,
)


# model parameters should take their exact length from the same native dimension owner
def BindAnnParams(
    Document: CadDocument,
    Parameters: dict[str, tuple[ArchiveNode, ArchiveNode, SketchEntity]],
    LinkValue: NativeLink,
    FeatureId: int,
) -> dict[str, Parameter]:
    BoundParameters: dict[str, Parameter] = {}
    for Value in Document.parameters:
        if Value.id not in Parameters:
            continue
        if Value.owner_id != f"sldprt:feature:{FeatureId}" or Value.value.unit != "mm":
            raise ValueError(
                "annular parameter must belong to the same sketch with millimetre units"
            )
        _, NativeParameter, _ = Parameters[Value.id]
        Metres = RequireScalar(NativeParameter.FieldsValue.get("f58"))
        BoundParameters[Value.id] = ReplaceValue(
            Value,
            value=ReplaceValue(Value.value, value=Metres * 1000),
            provenance=TypedProvenance(
                NativeNodeSpan(LinkValue, NativeParameter),
                f"{FeatureId}:{Value.name}",
            ),
            attributes=FreezeMapping(
                {
                    **Value.attributes,
                    "native_value": Metres,
                    "native_role": "driving",
                }
            ),
        )
    return BoundParameters


# the concentric chains and radii must be reached through the actual saved extrusion parent
def ReadAnnOwners(
    Model: NativeModel, Archive: SldprtArchive, SketchValue: Sketch
) -> tuple[
    NativeLink,
    ExtrudeOwner,
    ArchiveNode,
    tuple[SketchEntity, ...],
    dict[str, tuple[ArchiveNode, ArchiveNode, SketchEntity]],
]:
    LinkValue = ReadNativeLink(Archive, Model.active_configuration_id, ReadSource=True)
    Features = IndexFeatures(LinkValue)
    Profile = RequireNative(Features[Model.sketches[0].object_id], "moProfileFeature_c")
    if (
        Profile.FieldsValue.get("f3dc") != 0
        or Profile.FieldsValue.get("pd_f110") is not None
    ):
        raise ValueError("sketch and extrusion do not own an ordinary annular profile")
    Owner = ReadExtrude(LinkValue, Features[Model.operations[0].object_id], Features)
    if (
        Owner.IsReversed
        or Owner.ProfileValue is not Profile
        or Owner.ParentsValue != (Profile,)
    ):
        raise ValueError("sketch and extrusion do not own an ordinary annular profile")
    NativeSketch = RequireNative(Profile.FieldsValue.get("pd_f80"), "sgSketch")
    Circles = ReadAnnChains(Profile, NativeSketch, SketchValue)
    GeometryA, GeometryB = (Value.geometry for Value in Circles)
    if (
        not isinstance(GeometryA, CircleGeometry)
        or not isinstance(GeometryB, CircleGeometry)
        or IsSameMeasure(GeometryA.radius, GeometryB.radius)
    ):
        raise ValueError("sketch and extrusion do not own an ordinary annular profile")
    Targets = ReadAnnTargets(NativeSketch, Circles)
    return LinkValue, Owner, NativeSketch, Circles, Targets


# public sketch ids stay stable when the two resolved circle owners are attached
def BindAnnSketch(
    Document: CadDocument,
    SketchValue: Sketch,
    LinkValue: NativeLink,
    FeatureId: int,
    Circles: tuple[SketchEntity, ...],
    Parameters: dict[str, tuple[ArchiveNode, ArchiveNode, SketchEntity]],
    BoundParameters: dict[str, Parameter],
    Rules: tuple[SketchRelation, ...],
) -> CadDocument:
    CircleIds = {Circle.id for Circle in Circles}
    BoundRules: dict[str, SketchRelation] = {}
    for Relation in Rules:
        ParameterId = Relation.parameter_id
        if ParameterId is None:
            return Document
        Dimension, _, Target = Parameters[ParameterId]
        BoundRules[Relation.id] = ReplaceValue(
            Relation,
            kind="radius",
            references=(ConstraintRef(Target.id),),
            provenance=TypedProvenance(
                NativeNodeSpan(LinkValue, Dimension),
                f"{FeatureId}:g1:{Dimension.FieldsValue['f50']}",
            ),
        )
    return ReplaceValue(
        Document,
        parameters=tuple(
            BoundParameters.get(Value.id, Value) for Value in Document.parameters
        ),
        sketches=(
            ReplaceValue(
                SketchValue,
                entities=tuple(
                    (
                        ReplaceValue(Entity, construction=False)
                        if Entity.id in CircleIds
                        else Entity
                    )
                    for Entity in SketchValue.entities
                ),
                constraints=tuple(
                    BoundRules.get(Relation.id, Relation)
                    for Relation in SketchValue.constraints
                ),
                closed_profile_entity_ids=tuple((Circle.id,) for Circle in Circles),
                attributes=FreezeMapping(
                    {
                        **SketchValue.attributes,
                        "native_profile_count": len(Circles),
                        "typed_annular_profile": True,
                    }
                ),
            ),
        ),
    )


# circles and their radius constraints must publish atomically from the same sketch owner
def ProjectAnnular(
    Document: CadDocument, Model: NativeModel, Archive: SldprtArchive
) -> CadDocument:
    if (
        len(Model.sketches) != 1
        or len(Model.operations) != 1
        or len(Document.sketches) != 1
    ):
        return Document
    (SketchValue,) = Document.sketches
    if (
        SketchValue.closed_profile_entity_ids
        or sum(
            isinstance(Entity.geometry, CircleGeometry)
            for Entity in SketchValue.entities
        )
        != 2
    ):
        return Document
    try:
        LinkValue, Owner, NativeSketch, Circles, Targets = ReadAnnOwners(
            Model, Archive, SketchValue
        )
        Parameters = {
            Parameter.id: Targets[Parameter.name]
            for Parameter in Document.parameters
            if Parameter.id in SketchValue.parameter_ids and Parameter.name in Targets
        }
        BoundParameters = BindAnnParams(
            Document, Parameters, LinkValue, Model.sketches[0].object_id
        )
        Rules = tuple(
            Relation
            for Relation in SketchValue.constraints
            if Relation.parameter_id in Parameters
        )
        if (
            len(Parameters) != 2
            or len(Rules) != 2
            or len({Relation.parameter_id for Relation in Rules}) != 2
            or any(not Relation.driving or Relation.suppressed for Relation in Rules)
        ):
            return Document
    except (KeyError, TypeError, ValueError):
        return Document
    Projected = BindAnnSketch(
        Document,
        SketchValue,
        LinkValue,
        Model.sketches[0].object_id,
        Circles,
        Parameters,
        BoundParameters,
        Rules,
    )
    Projected = BindAnnCentre(Projected, LinkValue, NativeSketch)
    try:
        return BindAnnBoss(Projected, Owner, LinkValue, Model, Archive)
    except (ValueError, KeyError, TypeError):
        return Projected
