# SPDX-License-Identifier: MIT
"""Bound the first class-reference candidate using the typed archive map."""


class BodyBoundary(Exception):
    pass


def Candidate(stream, plan, records):
    from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps
    from convert.adapters.solidworks.Archive.Maps.FindClass import FindClass
    from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
    from convert.adapters.solidworks.Archive.Reading.GraphReader import GraphReader
    from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
    from convert.adapters.solidworks.Archive.Tags.ReadTag import ReadTag

    if not records or records[0].start != 6 or not records[0].class_name or not 1 <= plan.NativeId < 32767:
        return {}
    first = records[0]
    if sum(record.class_name == first.class_name for record in records) != 1:
        return {}

    def Boundary(reader, node):
        raise BodyBoundary()

    maps = ArchiveMaps(plan.NativeId)
    reader = GraphReader(BinaryReader(stream, first.start), maps, Boundary)
    try:
        ReadNodeMut(reader)
    except BodyBoundary:
        pass
    else:
        return {}
    owner = FindClass(maps, plan.NativeId)
    if owner.NameValue != first.class_name or maps.CounterValue != plan.NativeId + 2:
        return {}
    result = {}
    for record in records[1:]:
        if record.class_token is None:
            continue
        tag, end = ReadTag(stream, record.start, LimitValue=record.end)
        if tag.KindValue != "ClassRef" or end != record.start + 2 or tag.IndexValue != plan.NativeId:
            continue
        if record.class_token != (0x8000 | plan.NativeId):
            continue
        resolved = FindClass(maps, tag.IndexValue)
        if resolved != owner:
            continue
        result[record.start] = dict(native_class=resolved.NameValue, class_index=tag.IndexValue,
                                    declaration_offset=first.start,
                                    status="provisional_reference",
                                    premise="unverified_stream_header_is_map_base")
    return result
