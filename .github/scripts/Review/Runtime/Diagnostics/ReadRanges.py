from ObjectMap import ObjectMap


# malformed receipt ranges must not produce misleading delivery counters
def ReadRanges(
    Records: list[object], Entries: dict[str, object], Blobs: dict[str, object]
) -> tuple[dict[str, list[tuple[int, int]]], int]:
    Ranges: dict[str, list[tuple[int, int]]] = {}
    ReadCount = 0
    for RowData in Records:
        Record = ObjectMap(RowData)
        if Record in ({"event": "initialize"}, {"event": "tools/list"}):
            continue
        Entry = ObjectMap(Entries[str(Record["id"])])
        BlobInfo = ObjectMap(Blobs[str(Entry["oid"])])
        Start = Record["start"]
        Finish = Record["end"]
        if (
            Entry["type"] != "blob"
            or Record["sha256"] != BlobInfo["sha256"]
            or type(Start) is not int
            or type(Finish) is not int
            or not 0 <= Start <= Finish <= int(str(BlobInfo["bytes"]))
            or (Start == Finish and BlobInfo["bytes"] != 0)
        ):
            raise ValueError("Invalid recorded range")
        Ranges.setdefault(str(Entry["oid"]), []).append((Start, Finish))
        ReadCount += 1
    return Ranges, ReadCount
