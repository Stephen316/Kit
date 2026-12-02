from dataclasses import replace as ReplaceValue

from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Native import NativeModel
from convert.adapters.solidworks.Core.Partition.BindBodyFolder import BindBodyAtom
from convert.adapters.solidworks.Core.TypedResolved.ExtrudeOwner import ExtrudeOwner
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeSpan import NativeNodeSpan
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from interchange.Core.Common import FreezeMapping
from interchange.Enums.EnumFeatures import BooleanOp, FeatureKind
from interchange.document.Models.DocumentModel import CadDocument


# an authored merge setting is independent of the configured creation of the first solid
def ReadAnnOutput(OwnerValue: ExtrudeOwner, LinkValue: NativeLink) -> int:
    BossValue = OwnerValue.NodeValue
    FeatureId = NativeNodeId(BossValue)
    FlagsValue = LinkValue.ConfigValue.RootValue.FieldsValue
    RosterValue = NativeRecord(FlagsValue.get("fd88"))
    (ConfigRow,) = NativeRows(RosterValue.get("atoms"))
    AtomValue = RequireNative(ConfigRow.get("o"), "moAtom_c")
    AtomFields = AtomValue.FieldsValue
    AtomId = AtomFields.get("f140")
    Producer = BossValue.FieldsValue
    Created = NativeRecord(Producer.get("f528"))
    (OutputRow,) = NativeRows(Created.get("items"))
    (TokenRow,) = NativeRows(Producer.get("f498"))
    InputsValue = NativeRecord(NativeRecord(AtomFields.get("f60")).get("list"))
    if (
        RosterValue.get("n6c") != 1
        or Created.get("n") != 1
        or OutputRow.get("o") is not AtomValue
        or Producer.get("f530") is not None
        or Producer.get("f538") is not None
        or InputsValue.get("n") != 0
        or NativeRows(InputsValue.get("items"))
        or AtomFields.get("body_kind") != 0
        or AtomFields.get("f130") != FeatureId
        or AtomFields.get("f12c") != FeatureId
        or type(AtomId) is not int
        or AtomId <= 0
        or TokenRow.get("v") != AtomId
    ):
        raise ValueError(
            "the annular boss does not own the sole initial configured solid"
        )
    return AtomId


# root and dependency identity restrict operation projection to the witnessed first solid feature
def BindAnnBoss(
    Document: CadDocument,
    OwnerValue: ExtrudeOwner,
    LinkValue: NativeLink,
    Model: NativeModel,
    Archive: SldprtArchive,
) -> CadDocument:
    BossId = f"sldprt:feature:{NativeNodeId(OwnerValue.NodeValue)}"
    ProfileId = f"sldprt:feature:{NativeNodeId(OwnerValue.ProfileValue)}"
    (Feature,) = (
        StepValue for StepValue in Document.feature_timeline if StepValue.id == BossId
    )
    if (
        Feature.kind != FeatureKind.EXTRUSION
        or Feature.operation != BooleanOp.JOIN
        or Feature.input_feature_ids != (ProfileId,)
        or Feature.suppressed
        or LinkValue.ResolvedValue.RootsValue[-1] is not OwnerValue.NodeValue
    ):
        return Document
    MergeValue = OwnerValue.EndValue.FieldsValue.get("f128")
    if type(MergeValue) is not int or MergeValue not in (0, 1):
        return Document
    AtomId = ReadAnnOutput(OwnerValue, LinkValue)
    Updated = ReplaceValue(
        Feature,
        operation=BooleanOp.CREATE,
        attributes=FreezeMapping(
            {
                **Feature.attributes,
                "solidworks.native_merge_request": bool(MergeValue),
                "solidworks.configured_output_atom_id": AtomId,
                "solidworks.native_merge_request_owner": {
                    **NativeNodeSpan(LinkValue, OwnerValue.EndValue),
                    "field": "f128",
                },
            }
        ),
    )
    return ReplaceValue(
        BindAnnBody(Document, Model, Archive, BossId, AtomId),
        feature_timeline=tuple(
            Updated if StepValue is Feature else StepValue
            for StepValue in Document.feature_timeline
        ),
    )


# the body folder may refine the sole active design body of its proven producer
def BindAnnBody(
    Document: CadDocument,
    Model: NativeModel,
    Archive: SldprtArchive,
    BossId: str,
    AtomId: int,
) -> CadDocument:
    if len(Document.bodies) != 1 or len(Document.configurations) != 1:
        return Document
    (BodyValue,) = Document.bodies
    (ConfigValue,) = Document.configurations
    if (
        BodyValue.final_feature_id != BossId
        or BodyValue.topology.solid_count != 1
        or not ConfigValue.active
        or ConfigValue.attributes.get("native_configuration_id")
        != Model.active_configuration_id
    ):
        return Document
    BoundBody = BindBodyAtom(BodyValue, Model, Archive, AtomId)
    return ReplaceValue(Document, bodies=(BoundBody,))
