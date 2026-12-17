# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

import struct

from OperationFields import Require


def ReadOffsetOwner(raw, name, span, *, owner_id=None):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ArchiveError, ContainerMo
    from convert.adapters.solidworks.Container.Format import KitResolvedStream
    from convert.adapters.solidworks.Resolved.RectanglePart import ReadRectPart

    archive = SldprtArchive.from_bytes(raw)
    streams = archive.streams
    if owner_id is not None:
        Require(archive.format_version == 4 and ContainerMo(streams) == 19000
                and KitResolvedStream not in streams, "unsupported working offset archive generation")
    resolved = streams["Contents/Config-0-ResolvedFeatures"]
    try:
        part = ReadRectPart(streams["Contents/Config-0"], resolved, 19000,
                            HeaderData=streams.get("Contents/Config-0-ModelHeader"))
    except ArchiveError:
        return None
    boss = part.Boss
    if boss is None or boss["name"] != name or boss["start_mode"] != 5:
        return None
    Require(owner_id is None or boss["native_feature_id"] == owner_id, "typed offset belongs to another native object")
    Require(boss["offset"] == span.offset and boss["end"] == span.offset + span.length,
            "typed offset owner differs from feature provenance")
    display = boss["start_display"]
    Require(display is not None, "missing typed start display")
    offset = display["end"]
    Require(span.offset <= offset <= span.offset + span.length - 4, "offset flag outside owner")
    word, = struct.unpack_from("<i", resolved, offset)
    Require(word in (0, 1) and bool(word) is boss["start_reversed"], "invalid typed offset direction")
    return dict(value=word, offset=offset, width=4, encoding="i32le",
                owner="moFromEndSpec_c", member="f20", raw_type=5,
                display_object=display["object_index"],
                from_object=boss["from_end_object"],
                parameter_object=display["dimension"]["parameter_object"],
                parameter_offset=display["dimension"]["value_offset"],
                depth_metres=boss["depth_display"]["dimension"]["metres"],
                depth_offset=boss["depth_display"]["dimension"]["value_offset"],
                parameter_metres=display["dimension"]["metres"])
