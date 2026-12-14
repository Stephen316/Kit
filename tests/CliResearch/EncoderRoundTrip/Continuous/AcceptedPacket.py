from hashlib import sha256
from json import dumps, loads
from pathlib import Path
from subprocess import run


# accepted transport packets exercise supplemental receipts while leaving cad acceptance to its independent verifier
def AcceptedPacket(Checkout: Path, OutputPath: Path, PacketPath: Path) -> Path:
    PacketPath.mkdir()
    BatchPath = OutputPath / "Batch000001/BatchResult.json"
    FailurePath = PacketPath / "Failure.json"
    _ = FailurePath.write_bytes(BatchPath.read_bytes())
    Revision = run(
        ["git", "-C", str(Checkout), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    ).stdout.strip()
    SourcePath = Checkout / "Source.sldprt"
    TemplatePath = Checkout / "Template.prtdot"
    NativePath = PacketPath / "NativeAcceptance"
    NativePath.mkdir()
    NativeBatch = NativePath / "BatchResult.json"
    _ = NativeBatch.write_text(
        dumps({"transport_only": True, "trials": [{"depth_mm": 12.31}]}),
        encoding="utf-8",
    )
    Deployment: dict[str, object] = {
        "status": "accepted",
        "native_acceptance": "established",
        "checkout": str(Checkout),
        "revision": Revision,
        "source": str(SourcePath),
        "source_relative": "Source.sldprt",
        "source_sha256": sha256(SourcePath.read_bytes()).hexdigest(),
        "template": str(TemplatePath),
        "template_sha256": sha256(TemplatePath.read_bytes()).hexdigest(),
        "evidence": {
            "batch_sha256": sha256(NativeBatch.read_bytes()).hexdigest(),
            "native_reports": {},
        },
    }
    ResultPath = PacketPath / "Result.json"
    _ = ResultPath.write_text(
        dumps(
            {
                "status": "completed",
                "native_acceptance": "established",
                "base": Revision,
                "failure_sha256": sha256(FailurePath.read_bytes()).hexdigest(),
                "deployment": Deployment,
            }
        ),
        encoding="utf-8",
    )
    assert loads(ResultPath.read_bytes())["deployment"] == Deployment
    return ResultPath
