"""Build the reciprocal driver and analytic mass-cache changes."""

from dataclasses import replace
from math import pi

from convert.Formats.Fusion.DocumentCodec.Records.EmitDocSegment import EmitDocSegment
from convert.Formats.Fusion.SegmentCodec.Metadata.ReadMetaWire import ReadMetaWire


def change_fields(record, changes):
    remaining = set(changes)
    groups = []
    for group in record.Groups:
        fields = []
        for field in group.Fields:
            name = field.FieldName
            if name in changes:
                remaining.discard(name)
                field = replace(field, Value=changes[name])
            fields.append(field)
        groups.append(replace(group, Fields=tuple(fields)))
    return replace(record, Groups=tuple(groups)), remaining


def coordinates(value, xyz):
    axes = dict(zip(("x", "y", "z"), xyz, strict=True))
    if {field.FieldName for field in value.Fields} != set(axes):
        raise ValueError("Mass cache vector schema disagrees")
    return replace(
        value,
        Fields=tuple(replace(field, Value=axes[field.FieldName]) for field in value.Fields),
    )


def cylinder_cache(cache, center_xy, radius_mm, lower_mm, upper_mm):
    radius = radius_mm / 10
    height = (upper_mm - lower_mm) / 10
    center = (*[axis / 10 for axis in center_xy], (lower_mm + upper_mm) / 20)
    volume = pi * radius**2 * height
    area = 2 * pi * radius * (radius + height)
    lateral = volume * (3 * radius**2 + height**2) / 12
    central = (lateral, lateral, volume * radius**2 / 2)
    diagonal = tuple(
        central[index] + volume * sum(axis**2 for i, axis in enumerate(center) if i != index)
        for index in range(3)
    )
    off_diagonal = tuple(-volume * center[i] * center[j] for i, j in ((0, 1), (0, 2), (1, 2)))
    original = {f.FieldName: f.Value for g in cache.Groups for f in g.Fields}
    cache, missing = change_fields(
        cache,
        {
            "area": area,
            "volume": volume,
            "cog": coordinates(original["cog"], center),
            "moi": coordinates(original["moi"], diagonal),
            "moiOffDiag": coordinates(original["moiOffDiag"], off_diagonal),
        },
    )
    if missing:
        raise ValueError("Mass cache schema disagrees")
    return cache


def rebuild_segments(segments, replacements):
    seen = {key: set() for key in replacements}
    updated = []
    for segment in segments:
        records = []
        for record in segment.Records:
            key = (segment.Metadata.Header.SegmentId, record.ObjectId)
            if key in replacements:
                fields = replacements[key]
                record, remaining = change_fields(record, fields)
                changed = set(fields) - remaining
                if seen[key] & changed:
                    raise ValueError("Native field appears in multiple raw records")
                seen[key].update(changed)
            records.append(record)
        staged = replace(segment, Records=tuple(records))
        if staged != segment:
            regenerated = ReadMetaWire(
                EmitDocSegment(staged).Metadata, Segment=segment.Metadata.Header.Segment
            )
            previous = segment.Metadata
            if replace(
                regenerated, Primary=previous.Primary, Continuations=previous.Continuations
            ) != previous:
                raise ValueError("Reindexing changed nonpositional segment metadata")
            staged = replace(staged, Metadata=regenerated)
        updated.append(staged)
    if any(seen[key] != set(fields) for key, fields in replacements.items()):
        raise ValueError("Native graph changes did not reach all typed fields")
    return tuple(updated)
