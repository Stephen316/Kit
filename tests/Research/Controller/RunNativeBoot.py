from json import dumps as EncodeJson
from os import environ as KEnvironment
from pathlib import Path as FilePath
from subprocess import CompletedProcess, run as RunProcess
from sys import executable as PythonExe

from tests.Research.Controller.CatalogueExhaustedTests import PrepareFixture


# native startup process fixtures need stable installed path placeholders and isolated operator configuration
def RunNativeBoot(
    TmpPath: FilePath, SelectMode: str
) -> tuple[CompletedProcess[str], list[str], bytes]:
    Checkout = PrepareFixture(TmpPath)
    RunPath = TmpPath / "Run"
    HostPath = TmpPath / ".kit/desktop/SolidWorksHost.json"
    HostPath.parent.mkdir(parents=True)
    Installed = TmpPath / "Installed"
    _ = Installed.write_bytes(b"fixture path only")
    HostBytes = EncodeJson(
        {
            "executable": str(Installed),
            "interop_assembly": str(Installed),
            "verification_mode": "document_reopen",
        }
    ).encode()
    if SelectMode != "missing":
        _ = HostPath.write_bytes(HostBytes)
    Arguments = ["--catalogue", "fixture", "--workers=3"]
    if SelectMode == "explicit":
        Arguments.extend(("--solidworks-host", str(HostPath), "--capture-mode=holdout"))
    Automation = FilePath(__file__).resolve().parents[3] / "re/automation"
    Script = (
        "import json,sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]);"
        + "from EncoderRoundTrip.CatalogueProgramme import main;"
        + "print(json.dumps(main(Path(sys.argv[2]),Path(sys.argv[3]),3600,"
        + "json.loads(sys.argv[4]),False,False,False,native_defaults=sys.argv[5]=='yes')))"
    )
    Reply = RunProcess(
        [
            PythonExe,
            "-B",
            "-c",
            Script,
            str(Automation),
            str(Checkout),
            str(RunPath),
            EncodeJson(Arguments),
            "no" if SelectMode == "offline" else "yes",
        ],
        env={**KEnvironment, "HOME": str(TmpPath), "USERPROFILE": str(TmpPath)},
        capture_output=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    return Reply, Arguments, HostBytes
