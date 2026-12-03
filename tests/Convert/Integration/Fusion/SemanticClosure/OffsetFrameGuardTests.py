from pathlib import Path as FilePath

from tests.Convert.Commands.CliProcess import CliProcess
from tests.Convert.Integration.Fusion.Offsets.ChangeOffset import ChangeOffset
from tests.Convert.Integration.Fusion.SemanticClosure.MoveSnapshotFrame import (
    MoveSavedFrame,
)
from tests.Convert.Integration.Fusion.SemanticClosure.ReadFrameSample import (
    ReadFrameSample,
)


# selecting a supported frame must leave the reciprocal offset ownership guard active
def TestFrameOwner(TmpPath: FilePath) -> None:
    Sample = ReadFrameSample(True, "holdout_c", "restored")
    Modified = TmpPath / "WrongOwner.f3d"
    ChangeOffset(Sample.Source, Modified, "owner")
    Output = TmpPath / "Refused.json"
    Refusal = CliProcess(TmpPath, "decode", str(Modified), "--output", str(Output))
    assert Refusal.returncode == 1 and not Output.exists()
    assert "Native extrusion parameter owner is inconsistent" in Refusal.stderr
    assert "Traceback" not in Refusal.stderr


# world placed snapshot carriers must not receive a second translation from their saved profile transform
def TestFrameShift(TmpPath: FilePath) -> None:
    Sample = ReadFrameSample(False, "holdout_a", "edit_offset")
    Modified = TmpPath / "TranslatedSnapshot.f3d"
    _ = Modified.write_bytes(MoveSavedFrame(Sample.Source.read_bytes()))
    Output = TmpPath / "Refused.json"
    Refusal = CliProcess(TmpPath, "decode", str(Modified), "--output", str(Output))
    assert Refusal.returncode == 1 and not Output.exists()
    assert "Native dual body placement must be a complete identity" in Refusal.stderr
    assert "Traceback" not in Refusal.stderr
