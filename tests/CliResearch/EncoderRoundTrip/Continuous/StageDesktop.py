from pathlib import Path
from shutil import copyfile
from subprocess import run


# a separate git checkout exercises saved runtime pins through the actual controller process
def StageDesktop(TmpPath: Path) -> Path:
    SourceRoot = Path(__file__).resolve().parents[4]
    Checkout = TmpPath / "Checkout"
    Package = Checkout / "re/automation/EncoderRoundTrip"
    (Package / "DesktopRun").mkdir(parents=True)
    for RelPath in (
        "DesktopProgramme.py",
        "DesktopRun/Journal.py",
        "DesktopRun/Handoff.py",
        "DesktopRun/BatchRun.py",
    ):
        _ = copyfile(
            SourceRoot / "re/automation/EncoderRoundTrip" / RelPath, Package / RelPath
        )
    _ = copyfile(
        Path(__file__).with_name("ProtocolWorker.py"), Package / "Programme.py"
    )
    _ = copyfile(
        Path(__file__).with_name("HandoffProtocol.py"),
        Package / "CandidateDeployment.py",
    )
    _ = (Checkout / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    _ = (Checkout / "Source.sldprt").write_bytes(b"transport contract source")
    _ = (Checkout / "Template.prtdot").write_bytes(b"transport contract template")
    for GitArgs in (
        ("init",),
        ("add", "."),
        (
            "-c",
            "user.name=Controller",
            "-c",
            "user.email=controller@example.invalid",
            "commit",
            "-m",
            "transport contract",
        ),
    ):
        Result = run(
            ["git", "-C", str(Checkout), *GitArgs],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert Result.returncode == 0, Result.stderr
    return Checkout
