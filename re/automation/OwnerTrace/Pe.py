import struct


CLASSES = ('moExtrusion_c', 'moEndSpec_c', 'moDisplayDistanceDim_c',
           'moLengthParameter_c', 'moNodeName_c')


class Image:
    def __init__(self, data):
        self.data = data
        pe = self.u32(0x3c)
        if data[:2] != b'MZ' or data[pe:pe + 4] != b'PE\0\0':
            raise ValueError('pe_required')
        optional = pe + 24
        if self.u16(optional) != 0x20b or self.u16(pe + 4) != 0x8664:
            raise ValueError('amd64_pe32plus_required')
        self.base = self.u64(optional + 24)
        self.import_rva = self.u32(optional + 112 + 8)
        section = optional + self.u16(pe + 20)
        self.sections = []
        for i in range(self.u16(pe + 6)):
            off = section + 40 * i
            size, rva, rawsize, raw = struct.unpack_from('<IIII', data, off + 8)
            flags = self.u32(off + 36)
            self.sections.append((rva, size, raw, rawsize, flags))
        exception, size = struct.unpack_from('<II', data, optional + 112 + 24)
        offset = self.offset(self.base + exception)
        self.procedures = []
        for i in range(0, size, 12):
            start, end, unwind = struct.unpack_from('<III', data, offset + i)
            if start < end and self.executable(self.base + start):
                self.procedures.append((self.base + start, self.base + end))

    def u16(self, offset):
        return struct.unpack_from('<H', self.data, offset)[0]

    def u32(self, offset):
        return struct.unpack_from('<I', self.data, offset)[0]

    def u64(self, offset):
        return struct.unpack_from('<Q', self.data, offset)[0]

    def offset(self, address):
        rva = address - self.base
        for start, size, raw, rawsize, flags in self.sections:
            if start <= rva < start + min(size, rawsize):
                return raw + rva - start
        raise ValueError('unmapped_address')

    def address(self, offset):
        for start, size, raw, rawsize, flags in self.sections:
            if raw <= offset < raw + rawsize:
                return self.base + start + offset - raw
        raise ValueError('unmapped_offset')

    def executable(self, address):
        return any(start <= address - self.base < start + size and flags & 0x20000000
                   for start, size, raw, rawsize, flags in self.sections)

    def procedure(self, address):
        matches = [(start, end) for start, end in self.procedures if start <= address < end]
        if len(matches) != 1:
            raise ValueError('unique_unwind_boundary_required')
        return matches[0]

    def roots(self):
        roots = []
        for name in CLASSES:
            needle = ('.?AV' + name + '@@\0').encode('ascii')
            positions = []
            pos = self.data.find(needle)
            while pos >= 0:
                positions.append(pos)
                pos = self.data.find(needle, pos + 1)
            if len(positions) != 1:
                raise ValueError('unique_type_descriptor_required')
            descriptor = self.address(positions[0] - 16) - self.base
            pattern = struct.pack('<IIII', 1, 0, 0, descriptor)
            pos = self.data.find(pattern)
            count = 0
            while pos >= 0:
                locator = self.address(pos)
                hierarchy = self.u32(pos + 16)
                if self.u32(pos + 20) == locator - self.base and hierarchy:
                    h = self.offset(self.base + hierarchy)
                    if self.u32(h) == 0 and 0 < self.u32(h + 8) < 1024:
                        ref = self.data.find(struct.pack('<Q', locator))
                        while ref >= 0:
                            table = self.address(ref + 8)
                            target = self.u64(ref + 8 + 5 * 8)
                            if self.executable(target):
                                start, end = self.procedure(target)
                                if start == target:
                                    roots.append(dict(class_name=name, locator=locator, vtable=table,
                                                      address=target, end=end, slot=5))
                                    count += 1
                            ref = self.data.find(struct.pack('<Q', locator), ref + 1)
                pos = self.data.find(pattern, pos + 1)
            if count != 1:
                raise ValueError('unique_primary_serializer_required')
        return roots

    def imports(self):
        result = {}
        descriptor = self.offset(self.base + self.import_rva)
        for index in range(1024):
            off = descriptor + index * 20
            original, stamp, chain, name, first = struct.unpack_from('<IIIII', self.data, off)
            if not any((original, stamp, chain, name, first)):
                return result
            entries = self.offset(self.base + (original or first))
            for item in range(65536):
                value = self.u64(entries + item * 8)
                if not value:
                    break
                if value & (1 << 63):
                    continue
                text = self.offset(self.base + value) + 2
                end = self.data.find(b'\0', text, text + 4096)
                if end < 0:
                    raise ValueError('import_name_unbounded')
                result[format(self.base + first + item * 8, 'x')] = self.data[text:end].decode('ascii')
            else:
                raise ValueError('import_table_unbounded')
        raise ValueError('import_descriptor_unbounded')
