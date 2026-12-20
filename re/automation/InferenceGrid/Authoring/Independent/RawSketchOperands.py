# SPDX-License-Identifier: MIT
"""Read raw sketch dimension operands as unresolved research evidence."""

import hashlib
import struct

from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Adapter import NativePartModel


# raw operands retain source byte addresses without implying entity or geometry binding
def RawSketchOperands(data):
    if not isinstance(data, bytes):
        raise TypeError('expected archive bytes')
    archive = SldprtArchive.from_bytes(data, 'offline.sldprt')
    model = NativePartModel(archive, None)
    source = hashlib.sha256(data).hexdigest()
    result = []
    for sketch in model.sketches:
        for ordinal, dimension in enumerate(sketch.dimensions):
            if not dimension.operands:
                continue
            stream_name = dimension.native_stream or sketch.native_stream
            stream = archive.require(stream_name)
            operands = []
            for operand in dimension.operands:
                offset = operand.offset
                if offset < 0 or offset + 8 > len(stream):
                    raise ValueError('operand offset outside retained stream')
                kind, index = struct.unpack_from('<HH', stream, offset)
                if (kind, index) != (operand.kind_code, operand.entity_index) or stream[offset+4:offset+8] != b'\xff'*4:
                    raise ValueError('operand does not match retained stream')
                operands.append(dict(offset=offset, kind_code=kind, entity_index=index))
            result.append(dict(source_sha256=source, stream=stream_name,
                owner='sldprt:feature:' + str(sketch.object_id), dimension_name=dimension.name,
                dimension_ordinal=ordinal, dimension_offset=dimension.native_offset,
                role=dimension.native_role, operands=operands, association='unresolved'))
    return result
