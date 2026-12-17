from copy import deepcopy
from hashlib import sha256

from convert.adapters.solidworks import SldprtArchive
import convert.adapters.solidworks.Resolved.BossDepth as depth
from convert.adapters.solidworks.Resolved.RectanglePart import ReadRectPart
from OperationFields import Require


def TraceDepth(raw):
    streams = SldprtArchive.from_bytes(raw).streams
    original_reference, original_cache = depth.ReadDepthRefMut, depth.ReadCache
    reference = None
    records = []

    def ReadReference(cursor, *arguments):
        nonlocal reference
        reference = original_reference(cursor, *arguments)
        return reference

    def ReadCache(cursor):
        start = cursor.Offset
        copies = original_cache(cursor)
        parameter, geometry = deepcopy(reference)
        records.append(dict(parameter=parameter, reference=geometry,
                            cache_offset=start, cache_end=cursor.Offset, copies=copies))
        return copies

    depth.ReadDepthRefMut, depth.ReadCache = ReadReference, ReadCache
    try:
        part = ReadRectPart(streams['Contents/Config-0'],
                            streams['Contents/Config-0-ResolvedFeatures'],19000,
                            HeaderData=streams['Contents/Config-0-ModelHeader'])
    finally:
        depth.ReadDepthRefMut, depth.ReadCache = original_reference, original_cache
    Require(part.Boss is not None, 'complete typed boss unavailable')
    Require(len(records)==2, 'expected depth and start display owners')
    return dict(boss=part.Boss, displays=records,
                resolved_sha256=sha256(streams['Contents/Config-0-ResolvedFeatures']).hexdigest())
