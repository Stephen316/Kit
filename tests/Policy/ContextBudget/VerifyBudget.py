from pathlib import Path
from typing import cast as CastValue

from tests.Policy.ContextBudget.GitCommand import GitCommand


# each available snapshot must match its immutable git object including independent target changes
def VerifySnapshots(
    RootPath: Path,
    Context: dict[str, object],
    BeforeSha: str,
    HeadValue: str,
    TargetSha: str,
) -> None:
    Sources = CastValue(list[dict[str, object]], Context["files"])
    for Source in Sources:
        if "omitted" in Source:
            continue
        FileName = str(Source["path"])
        for FieldKey, Revision in (
            ("before", BeforeSha),
            ("after", HeadValue),
            ("target", TargetSha),
        ):
            SourcePath = (
                str(Source.get("previous_path", FileName))
                if FieldKey in ("before", "target")
                else FileName
            )
            assert (
                Source["before"]
                if FieldKey == "target" and Source.get("target_matches_before")
                else Source[FieldKey]
            ) == GitCommand(RootPath, "show", Revision + ":" + SourcePath)


# total size and missing source gates remain separate from eliminating duplicate patch text
def VerifyBudget(CaseName: str, Context: dict[str, object], ContentSize: int) -> None:
    Sources = CastValue(list[dict[str, object]], Context["files"])
    assert ContentSize <= 900000
    assert Context["input_complete"] is (
        CaseName
        in ("small", "redundant", "footerpatch", "renamepatch", "many", "samebase")
    )
    if CaseName in ("redundant", "footerpatch"):
        assert len(Sources) == (30 if CaseName == "redundant" else 3) and any(
            Source["patch"] is None for Source in Sources
        )
        assert not any("omitted" in Source for Source in Sources)
    if CaseName == "small":
        assert all(isinstance(Source["patch"], str) for Source in Sources)
    if CaseName in ("binary", "oversized", "footeromit"):
        assert any("omitted" in Source for Source in Sources)
    if CaseName == "count":
        assert len(Sources) == 80 and Context["omitted_file_count"] == 1
    if CaseName == "many":
        assert len(Sources) == 48 and Context["omitted_file_count"] == 0
    if CaseName == "samebase":
        assert len(Sources) == 45
        assert all(
            Source.get("target_matches_before") is True and Source["target"] is None
            for Source in Sources
        )
    if CaseName.startswith("rename"):
        Renamed = next(Source for Source in Sources if Source["status"] == "renamed")
        assert Renamed["path"] == "ZRenamed02.txt"
        assert Renamed["previous_path"] == "Source02.txt"
        if CaseName == "renamepatch":
            assert Renamed["patch"] is None and "omitted" not in Renamed
        else:
            assert "omitted" in Renamed
