from typing import cast

# this explicit quality only list never includes security queries
KQualityRules = frozenset(
    (
        "js/redundant-operation",
        "js/comparison-between-incompatible-types",
        "js/unneeded-defensive-code",
        "js/trivial-conditional",
        "js/unreachable-statement",
        "js/useless-assignment-to-local",
        "js/use-before-declaration",
        "js/superfluous-trailing-arguments",
        "js/automatic-semicolon-insertion",
    )
)


# every primary location must map exclusively to the same locked dependency on every affected line
def Classify(
    Result: dict[str, object], RuleInfo: dict[str, object], Owners: dict[int, set[str]]
) -> str | None:
    if RuleInfo.get("id") != Result.get("ruleId"):
        return None
    Properties = cast(dict[str, object], RuleInfo.get("properties", {}))
    if Result.get("ruleId") not in KQualityRules or Result.get(
        "level", "warning"
    ) not in ("warning", "note"):
        return None
    if (
        "security" in cast(list[object], Properties.get("tags", []))
        or "security-severity" in Properties
    ):
        return None
    Packages: set[str] = set()
    Locations = cast(list[dict[str, object]], Result.get("locations", []))
    if not Locations:
        return None
    for Location in Locations:
        Physical = cast(dict[str, object], Location.get("physicalLocation", {}))
        if (
            cast(dict[str, object], Physical.get("artifactLocation", {})).get("uri")
            != "Documentation/Planning/Generated/Board.js"
        ):
            return None
        Region = cast(dict[str, object], Physical.get("region", {}))
        First = Region.get("startLine", 0)
        LastLine = Region.get("endLine", First)
        if (
            type(First) is not int
            or type(LastLine) is not int
            or not 1 <= First <= LastLine <= First + 10000
        ):
            return None
        for LineValue in range(First, LastLine + 1):
            Names = Owners.get(LineValue, set())
            if len(Names) != 1 or "" in Names:
                return None
            Packages.update(Names)
    return next(iter(Packages)) if len(Packages) == 1 else None
