"""Construct the proved visual and database sidecars of the saved line Boss."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import PureWindowsPath
from struct import unpack_from
from types import SimpleNamespace
from uuid import UUID

from ExchangePack import PackExchange
from PartConfigHeaderDb import EncodeConfigHeaderDb, KConfigDb
from PartObjectExchange import EncodeObjectExchangeDb, KObjectDb, ObjectExchange
from PartPmiDatabase import AnnotationRecord, KPmiDb, PmiLength
from SavedLineResolved import proven_depth
from UnqlitePage import WriteSingleBucket
from VerifyConfigHeaderDb import ReadHeaderIdentity
from VerifyObjectExchangeDb import LiveRecords, ReadExchangeKeys
from VisualState.VisualStateArchive import EncodeVisualState
from VisualState.VisualStateModel import KVisualStateMember, VisualState
from VisualState.VisualStateReadback import DecodeVisualState
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName


@dataclass(frozen=True)
class SavedSidecars:
    visual: VisualState
    exchange_config: tuple[UUID, datetime]
    pmi_key: UUID
    pmi_time: datetime
    pmi_length: PmiLength
    pmi_component: str
    object_exchange: ObjectExchange
    exchange_system: object


def read_database_time(data):
    (value,) = unpack_from(">I", data, 11)
    return datetime(1980 + (value >> 25), (value >> 21) & 15, (value >> 16) & 31,
                    (value >> 11) & 31, (value >> 5) & 63, (value & 31) * 2)


def exchange_system(link):
    nodes = IndexFeatures(link)

    def modeled_owner(feature_id):
        node = nodes[feature_id]
        return SimpleNamespace(Name=ReadNativeName(node), TreeId=feature_id,
                               Feature=SimpleNamespace(UpdateStamp=node.FieldsValue["f29c"]))

    return SimpleNamespace(Folders=(modeled_owner(25),), Planes=tuple(modeled_owner(index) for index in (2, 3, 4)))


def capture_saved_sidecars(archive, link, indices):
    visual = DecodeVisualState(archive.require(KVisualStateMember), 19000)
    logs = link.ConfigValue.HeaderValue.FieldsValue["f20"].FieldsValue["items"]
    created = {item.FieldsValue["id"]: item.FieldsValue["items"][0].FieldsValue["f18"] for item in logs}
    if visual.ConfigurationId != 0 or any(owner.Created != created.get(owner.FeatureId)
            for owner in visual.Owners[1:]):
        raise ValueError("the saved display state references a foreign feature or configuration")
    configuration_data = archive.require(KConfigDb)
    archive_pmi = archive.require(KPmiDb)
    (key, value), = LiveRecords(archive_pmi)
    identifier = UUID(key.decode("ascii"))
    if identifier.version != 4 or str(identifier).encode("ascii") != key:
        raise ValueError("saved PMI dimension requires one valid annotation identity")
    length = PmiLength(indices.depth[0], indices.boss[1], 0, proven_depth(link), True)
    identity = link.ConfigValue.HeaderValue.FieldsValue["header"].SelfFile
    component = PureWindowsPath(indices.part.SavedPath).stem if identity.PathValue else identity.NameValue
    if value != PackExchange(AnnotationRecord(length, component)):
        raise ValueError("saved PMI record differs from its single exact driving dimension")
    archive_exchange = archive.require(KObjectDb)
    exchange = ReadExchangeKeys(archive_exchange, LiveRecords(archive_exchange))
    return SavedSidecars(visual, ReadHeaderIdentity(configuration_data), identifier,
        read_database_time(archive_pmi), length, component, exchange, exchange_system(link))


def emit_saved_sidecars(state):
    pmi = ((str(state.pmi_key).encode("ascii"), PackExchange(AnnotationRecord(state.pmi_length, state.pmi_component))),)
    return {
        KVisualStateMember: EncodeVisualState(19000, state.visual),
        KConfigDb: EncodeConfigHeaderDb(19000, *state.exchange_config),
        KPmiDb: WriteSingleBucket(state.pmi_time, pmi),
        KObjectDb: EncodeObjectExchangeDb(19000, state.object_exchange, state.exchange_system),
    }
