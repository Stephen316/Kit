from pathlib import Path as FilePath
from tempfile import TemporaryDirectory as TempDirectory

from convert.adapters.Staging.PathStaging import PublishOutput


# prepared and measured outputs share atomic publication without replacing existing paths
def StageSpanBytes(Payload: bytes, Target: FilePath) -> None:
    with TempDirectory(dir=Target.parent, prefix=".kit-") as Directory:
        StagedFile = FilePath(Directory) / "Candidate.f3d"
        if StagedFile.write_bytes(Payload) != len(Payload):
            raise OSError("incomplete Fusion archive write")
        PublishOutput(StagedFile, Target, False)
