from json import loads as LoadJson
from pathlib import Path as FilePath

from tests.Convert.Integration.Fusion.Offsets.OffsetCase import OffsetCase


# the regression takes archive digests and observed measurements from independent native capture
def ReadFrameSample(Expanded: bool, CaseName: str, SavedState: str) -> OffsetCase:
    RootPath = FilePath(__file__).resolve().parents[5] / "re/Fusion/OffsetStart20261127"
    if Expanded:
        RootPath /= "Expansion"
    Capture = LoadJson((RootPath / "Capture.json").read_bytes())
    (CaseValue,) = (Value for Value in Capture["cases"] if Value["id"] == CaseName)
    Filename = (
        f"{CaseName}.f3d"
        if SavedState == "baseline"
        else f"{CaseName}_{SavedState}.f3d"
    )
    (Archive,) = (Value for Value in CaseValue["archives"] if Value["file"] == Filename)
    StageName = "restore_offset" if SavedState == "restored" else SavedState
    (Observation,) = (
        Value["value"]
        for Value in CaseValue["observations"]
        if Value["stage"] == StageName
    )
    return OffsetCase(RootPath / "Native" / Filename, Archive["sha256"], Observation)
