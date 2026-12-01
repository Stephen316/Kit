from typing import cast

# signed base64 deltas reconstruct the original sources assigned by the pinned bundler
KAlphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


# malformed or oversized mapping values fail closed rather than inventing source ownership
def DecodeValues(TextValue: str) -> list[int]:
    Values: list[int] = []
    Value = Shift = 0
    for Character in TextValue:
        Digit = KAlphabet.index(Character)
        Value |= (Digit & 31) << Shift
        if Shift > 60:
            raise ValueError("Oversized source mapping")
        if Digit & 32:
            Shift += 5
            continue
        Values.append(-(Value >> 1) if Value & 1 else Value >> 1)
        Value = Shift = 0
    if Shift:
        raise ValueError("Truncated source mapping")
    return Values


# mixed and unmapped generated lines cannot establish exclusive dependency ownership
def ReadOwners(MapData: dict[str, object]) -> dict[int, set[str]]:
    Owners: dict[int, set[str]] = {}
    Source = 0
    for LineValue, TextValue in enumerate(cast(str, MapData["mappings"]).split(";"), 1):
        Names: set[str] = set()
        for Segment in TextValue.split(","):
            if not Segment:
                continue
            Values = DecodeValues(Segment)
            if len(Values) not in (1, 4, 5):
                raise ValueError("Invalid source mapping segment")
            if len(Values) == 1:
                Names.add("")
                continue
            Source += Values[1]
            if not 0 <= Source < len(cast(list[str], MapData["sources"])):
                raise ValueError("Source mapping index outside inventory")
            Names.add(cast(list[str], MapData["sources"])[Source])
        Owners[LineValue] = Names
    return Owners
