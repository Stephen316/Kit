from dataclasses import replace


def corrupt_owner(payload, kind):
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument

    doc = ReadDocument(payload)
    graph = BuildGraph(doc)
    context = SelectExtrusion(graph)
    if kind == "owner":
        target = context.Along
        key, value = "rrOwnerFeature", context.Sketch.Fields["rDcNode"]
    elif kind == "reciprocal":
        target = graph.Resolve(context.Along.Fields["parameter"])
        key, value = "dcParameter", context.Extrude.Fields["rTaperAngle"]
    else:
        raise ValueError(f"Unknown independent malformed control {kind}")
    changes = 0

    def field(entry):
        nonlocal changes
        if entry.FieldName != key:
            return entry
        changes += 1
        assert entry.Value != value
        return replace(entry, Value=value)

    def record(entry):
        return replace(entry, Groups=tuple(replace(group, Fields=tuple(map(field, group.Fields)))
                                           for group in entry.Groups))

    segments = tuple(replace(segment, Records=tuple(
        record(entry) if entry.ObjectId == target.ObjectId else entry for entry in segment.Records
    )) if segment.Metadata.Header.SegmentId == target.SegmentId else segment for segment in doc.Segments)
    assert changes == 1
    return EmitParsed(replace(doc, Segments=segments))
