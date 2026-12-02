from dataclasses import replace as Replace

from convert.adapters.solidworks.Archive.ContentBody.ReadBody import ReadBody
from convert.adapters.solidworks.Archive.ContentBody.ReadFolders import (
    KBodyFolderStream,
)
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Format import PART_FORMAT_ID as KPartFormatId
from convert.adapters.solidworks.Core.Native import NativeModel
from interchange.Core.Common import FreezeMapping
from interchange.Features.FeatureBody import DesignBody
from interchange.Records.RecordProvenance import Provenance


# the body folder can identify only an atom reachable from the fully bound terminal boss
def BaseBodyAtom(Model: NativeModel) -> int | None:
    if len(Model.operations) != 1:
        return None
    (Operation,) = Model.operations
    if not Operation.creates_base_body:
        return None
    Owners = tuple(
        Sketch for Sketch in Model.sketches if Sketch.object_id == Operation.profile_id
    )
    if len(Owners) != 1 or (Rectangle := Owners[0].rectangle) is None:
        return None
    BossValue = Rectangle.Boss
    if BossValue is None or BossValue["native_feature_id"] != Operation.object_id:
        return None
    return BossValue["body_atom_id"]


# compatibility folder evidence can replace only an otherwise unnamed design body
def BindBodyFolder(
    BodyValue: DesignBody, Model: NativeModel, Archive: SldprtArchive
) -> DesignBody:
    AtomId = BaseBodyAtom(Model)
    if AtomId is None:
        return BodyValue
    return BindBodyAtom(BodyValue, Model, Archive, AtomId)


# separately proven body atoms share the same strict name and visibility folder parser
def BindBodyAtom(
    BodyValue: DesignBody, Model: NativeModel, Archive: SldprtArchive, AtomId: int
) -> DesignBody:
    if BodyValue.provenance is not None or len(Model.configurations) != 1:
        return BodyValue
    (Config,) = Model.configurations
    if Config.configuration_id != Model.active_configuration_id:
        return BodyValue
    if (BlobValue := Archive.get(KBodyFolderStream)) is None:
        return BodyValue
    State = ReadBody(BlobValue, Config.name, AtomId)
    if State is None:
        return BodyValue
    return Replace(
        BodyValue,
        name=State.NameValue,
        provenance=Provenance(KPartFormatId, str(AtomId), spans=State.Spans),
        attributes=FreezeMapping(
            {
                **BodyValue.attributes,
                "native_body_atom_id": AtomId,
                "solidworks.body_visible": State.Visible,
            }
        ),
    )
