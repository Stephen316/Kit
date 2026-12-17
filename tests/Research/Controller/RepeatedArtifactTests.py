from hashlib import sha256 as DigestBytes
from json import dumps as EncodeJson, loads as ParseJson
from pathlib import Path as FilePath

from tests.Research.JobClient import JobClient


# repeated intake must retain immutable evidence while still refusing a corrupted existing artifact
def CheckRepeatBind(TmpPath: FilePath) -> None:
    Client = JobClient(TmpPath)
    SourcePath = TmpPath / "Source.json"
    Content = EncodeJson({"source": "independent intake evidence"}).encode("utf-8")
    _ = SourcePath.write_bytes(Content)
    Checksum = DigestBytes(Content).hexdigest()
    FirstResult = ParseJson(Client.RunCli("bind", "source", str(SourcePath)))
    TargetPath = TmpPath / "State/objects" / Checksum[:2] / Checksum
    Original = TargetPath.stat()
    for Binding in ("source", "other"):
        Response = ParseJson(Client.RunCli("bind", Binding, str(SourcePath)))
        assert Response["sha256"] == FirstResult["sha256"] == Checksum
        assert TargetPath.read_bytes() == Content
        assert TargetPath.stat().st_mtime_ns == Original.st_mtime_ns
    _ = TargetPath.write_bytes(b"corrupt evidence")
    _ = Client.RunCli("bind", "third", str(SourcePath), ExitCode=1)
    assert TargetPath.read_bytes() == b"corrupt evidence"
