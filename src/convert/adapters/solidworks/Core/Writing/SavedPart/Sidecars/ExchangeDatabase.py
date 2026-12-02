# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from datetime import datetime as DateTime
from struct import Struct, pack as PackBytes

# exchange streams use the ordinary three page form without overflow cells
KPageSize = 4096

# the public storage engine identifies the pager and hash mapping independently
KMagic = 0xDB7C2712

# the mapped bucket header identifies the sole populated logical bucket
KBucketMagic = 0xFA782DCB

# the live chain follows offsets while freed cells remain outside the semantic record set
KCell = Struct(">IIQHQ")

# the bucket stores a live head and free tail before any record payload
KBucket = Struct(">HHQ")

# typed output places one free block after the freshly allocated live records
KFree = Struct(">HH")


# pager and bucket records depend on the same public unqlite key digest
def KeyHash(RecordKey: bytes) -> int:
    Value = 5381
    for KeyByte in RecordKey[:2048]:
        Value = (Value * 33 + KeyByte) & 0xFFFFFFFF
    return Value


# explicit clock fields preserve database dates independently of the current time
def DatabasePages(Created: DateTime) -> bytes:
    Clock = (
        (Created.year - 1980) << 25
        | Created.month << 21
        | Created.day << 16
        | Created.hour << 11
        | Created.minute << 5
        | Created.second // 2
    )
    Header = (
        b"unqlite" + PackBytes(">IIIIH", KMagic, Clock, 512, KPageSize, 4) + b"hash"
    )
    Mapping = PackBytes(
        ">IIQQQQIQQ", KBucketMagic, KeyHash(b"chm@symisc"), 0, 0, 1, 0, 1, 0, 2
    )
    return Header.ljust(KPageSize, b"\0") + Mapping.ljust(KPageSize, b"\0")


# regenerated indices use typed live records while discarding freed storage
def WriteDatabase(Created: DateTime, Records: tuple[tuple[bytes, bytes], ...]) -> bytes:
    BucketPage = bytearray(KPageSize)
    Offset = KBucket.size
    Previous = 0
    RecordKeys: set[bytes] = set()
    for RecordKey, Value in Records:
        CellSize = KCell.size + len(RecordKey) + len(Value)
        CellEnd = Offset + CellSize
        if (
            not RecordKey
            or RecordKey in RecordKeys
            or CellSize >= KPageSize // 2
            or CellEnd + KFree.size > KPageSize
        ):
            raise ValueError(
                "saved exchange record requires an unsupported bucket allocation"
            )
        KCell.pack_into(
            BucketPage,
            Offset,
            KeyHash(RecordKey),
            len(RecordKey),
            len(Value),
            Previous,
            0,
        )
        BucketPage[Offset + KCell.size : CellEnd] = RecordKey + Value
        RecordKeys.add(RecordKey)
        Previous, Offset = Offset, CellEnd
    if not RecordKeys:
        raise ValueError("saved exchange database requires populated typed records")
    KBucket.pack_into(BucketPage, 0, Previous, Offset, 0)
    KFree.pack_into(BucketPage, Offset, 0, KPageSize - Offset)
    return DatabasePages(Created) + bytes(BucketPage)


# bounded source decoding refuses overflow and proves that each observed key owns its live cell
def ReadDatabase(
    SourceData: bytes, ExpectedCount: int
) -> tuple[DateTime, tuple[tuple[bytes, bytes], ...]]:
    if len(SourceData) != 3 * KPageSize:
        raise ValueError("saved exchange database requires three ordinary pages")
    Clock = int.from_bytes(SourceData[11:15], "big")
    Created = DateTime(
        1980 + (Clock >> 25),
        (Clock >> 21) & 15,
        (Clock >> 16) & 31,
        (Clock >> 11) & 31,
        (Clock >> 5) & 63,
        (Clock & 31) * 2,
    )
    if SourceData[: 2 * KPageSize] != DatabasePages(Created):
        raise ValueError(
            "saved exchange database has an unsupported pager or bucket map"
        )
    return Created, ReadBucket(SourceData[2 * KPageSize :], ExpectedCount)


# bucket traversal has its own bounds and does not depend on database header fields
def ReadBucket(
    BucketPage: bytes, ExpectedCount: int
) -> tuple[tuple[bytes, bytes], ...]:
    Offset, _, Slave = KBucket.unpack_from(BucketPage)
    if Slave:
        raise ValueError("saved exchange database must have one bucket")
    Entries: dict[int, tuple[bytes, bytes]] = {}
    CellEnds: dict[int, int] = {}
    while Offset:
        if (
            not KBucket.size <= Offset <= KPageSize - KCell.size
            or Offset in Entries
            or len(Entries) >= ExpectedCount
        ):
            raise ValueError("saved exchange database has an invalid live cell chain")
        CellHash, KeySize, ValueSize, Prior, Overflow = KCell.unpack_from(
            BucketPage, Offset
        )
        KeyStart = Offset + KCell.size
        ValueStart = KeyStart + KeySize
        CellEnd = ValueStart + ValueSize
        if Overflow or KeySize not in (3, 36) or CellEnd > KPageSize:
            raise ValueError("saved exchange database has an unsupported live cell")
        RecordKey = BucketPage[KeyStart:ValueStart]
        if CellHash != KeyHash(RecordKey) or any(
            Offset < PriorEnd and PriorStart < CellEnd
            for PriorStart, PriorEnd in CellEnds.items()
        ):
            raise ValueError("saved exchange database has invalid cell ownership")
        Entries[Offset] = RecordKey, BucketPage[ValueStart:CellEnd]
        CellEnds[Offset] = CellEnd
        Offset = Prior
    Records = tuple(Entries[Index] for Index in sorted(Entries))
    if (
        len(Records) != ExpectedCount
        or len({RecordKey for RecordKey, _ in Records}) != ExpectedCount
    ):
        raise ValueError(
            "saved exchange database has an unsupported live record roster"
        )
    return Records
