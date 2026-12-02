# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from __future__ import annotations as Annotations

from dataclasses import dataclass as DataClass
from math import isfinite as IsFinite
from struct import pack as PackBytes
from uuid import UUID

from convert.adapters.solidworks.Core.Writing.SavedPart.Sidecars.ExchangeDatabase import (
    ReadDatabase,
    WriteDatabase,
)


# the standalone document preserves one fixed ordered representation of exchange values
@DataClass(frozen=True, slots=True)
class ExchangeMap:
    Entries: tuple[tuple[str, KExchangeValue], ...]


# repeated property names and token types are part of the ordinary exchange grammar
KExchangeValue = (
    bool | int | float | str | ExchangeMap | tuple[float | ExchangeMap, ...]
)

# top level indices identify the native default standalone configuration and record families
KConfiguration = "Default"

# the configuration identity is separate from the object exchange record allocation
KConfigurationMember = "Contents/3DExperienceExchange_ConfigHeader"

# one object table stores the standard datum links and selection folder
KObjectMember = "Contents/3DExperienceExchange2"

# the primary driving depth is the sole supported annotation entry
KPmiMember = "Contents/PMISemanticDataDB"


# native exchange bytes require integer and boolean tokens to remain distinct across repeated map fields
def EncodeExchange(Value: KExchangeValue) -> bytes:
    if isinstance(Value, ExchangeMap):
        Count = len(Value.Entries)
        MapHeader = (
            bytes((0x80 | Count,)) if Count < 16 else PackBytes(">BH", 0xDE, Count)
        )
        return MapHeader + b"".join(
            EncodeExchange(FieldName) + EncodeExchange(Field)
            for FieldName, Field in Value.Entries
        )
    if isinstance(Value, tuple):
        if len(Value) > 15:
            raise ValueError("saved exchange array exceeds the compact format")
        return bytes((0x90 | len(Value),)) + b"".join(
            EncodeExchange(ItemValue) for ItemValue in Value
        )
    if isinstance(Value, bool):
        return bytes((0xC3 if Value else 0xC2,))
    if isinstance(Value, str):
        TextValue = Value.encode("utf-8")
        if len(TextValue) < 32:
            return bytes((0xA0 | len(TextValue),)) + TextValue
        if len(TextValue) <= 255:
            return PackBytes(">BB", 0xD9, len(TextValue)) + TextValue
        raise ValueError("saved exchange text exceeds the supported short format")
    if isinstance(Value, float):
        if not IsFinite(Value):
            raise ValueError("saved exchange number must be finite")
        return PackBytes(">Bd", 0xCB, Value)
    return EncodeInteger(Value)


# ordinary exchange integers must retain the smallest witnessed messagepack representation
def EncodeInteger(Value: int) -> bytes:
    if -32 <= Value <= 127:
        return bytes((Value & 0xFF,))
    if 128 <= Value <= 255:
        return PackBytes(">BB", 0xCC, Value)
    if 256 <= Value <= 65535:
        return PackBytes(">BH", 0xCD, Value)
    if 65536 <= Value <= 0xFFFFFFFF:
        return PackBytes(">BI", 0xCE, Value)
    raise ValueError("saved exchange integer is outside the ordinary token domain")


# each standalone native record must preserve its canonical uuid text and namespace
def BuildRecordKey(SourceKey: bytes) -> bytes:
    TextValue = SourceKey.decode("ascii")
    Identity = UUID(TextValue)
    if Identity.version != 4 or str(Identity) != TextValue:
        raise ValueError("saved exchange record requires a canonical version four UUID")
    return str(Identity).encode("ascii")


# regenerated values are checked against the originating live records before fresh allocation
def BuildExchange(SourceData: bytes, Values: tuple[ExchangeMap, ...]) -> bytes:
    Clock, Records = ReadDatabase(SourceData, len(Values))
    Generated: list[tuple[bytes, bytes]] = []
    for (SourceKey, Saved), Value in zip(Records, Values, strict=True):
        RecordKey = BuildRecordKey(SourceKey)
        Payload = EncodeExchange(Value)
        if Payload != Saved:
            raise ValueError("saved exchange record differs from its typed model owner")
        Generated.append((RecordKey, Payload))
    return WriteDatabase(Clock, tuple(Generated))


# the ordinary configuration row follows the selected standalone configuration ownership
def ConfigRecord() -> ExchangeMap:
    return ExchangeMap(
        (
            ("_3dExpType", 0),
            ("class", "dmConfigHeader_c"),
            ("configHeaderfamilyMemberID", -2),
            ("id", 0),
            ("name", KConfiguration),
            ("repParent", ""),
        )
    )


# the annotation references the actual local boss and its positive native binary distance
def PmiRecord(
    DepthName: str, BossName: str, Metres: float, Component: str
) -> ExchangeMap:
    if (
        not Component
        or any(Character in Component for Character in "<>\0")
        or any(
            not FieldName or any(Character in FieldName for Character in "@\0")
            for FieldName in (DepthName, BossName)
        )
        or not IsFinite(Metres)
        or Metres <= 0.0
    ):
        raise ValueError("saved PMI requires one owned positive local driving length")
    Dimension = ExchangeMap(
        (
            ("class", "DimSemData"),
            ("dimItemName", ""),
            ("dimSubType", "Linear"),
            ("isBasic", False),
            ("isInspection", False),
            ("isReferenceOnly", False),
            ("valPrecision", 2),
            ("value", Metres),
        )
    )
    return ExchangeMap(
        (
            ("annoType", 1),
            ("bottomText", ""),
            ("cadText", f"{DepthName}@{BossName}"),
            ("dimBaseStd", 4),
            ("dimItems", (Dimension,)),
            ("dimText", "<DIM>"),
            ("dimType", 1),
            ("dimXpertAnnotation", False),
            ("dispListText", ""),
            (
                "iDString",
                f"<objID=0><config Name={KConfiguration},ID=0><component Name={Component}.SLDPRT>",
            ),
            ("instanceCount", 1),
            ("prefixText", ""),
            ("suffixText", ""),
            ("supressState", False),
            ("topText", ""),
        )
    )
