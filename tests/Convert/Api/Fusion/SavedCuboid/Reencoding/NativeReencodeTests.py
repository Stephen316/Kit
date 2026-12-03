from hashlib import sha256 as HashBytes
from os import environ as CurrentEnv
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as KPythonPath

from pytest import mark as MarkTests

from convert import open_document as OpenDocument
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from tests.Convert.Integration.Fusion.RunFusionCli import RunFusionCli


# exact measured outputs must be reproduced through the public sdk in a fresh process
@MarkTests.parametrize(
    ("SourcePath", "Driver", "Height", "Digest"),
    (
        (
            "re/Fusion/SwarmSpanNativeAudit/SpanPreparation/Publication/NativeCuboidRoundtrip/Edited.f3d",
            "height",
            25.0,
            "1c464127944d06370c3cdf7cf29d87549351b4ac72bd5a83b154963f5d7e4b6e",
        ),
        (
            "re/Fusion/SwarmSpanNativeAudit/SpanPreparation/Publication/NativeCuboidRoundtrip/Restored.f3d",
            "height",
            20.0,
            "65b6a038466c188c772475270c7aa51057545eb31c194251aa11ad59e2d1dff2",
        ),
        (
            "re/Fusion/SavedCuboidRoundTrip/Corpus/HoldoutControl.f3d",
            "kitHeight",
            31.400000000000002,
            "49c9cb0fd3457330120b3114c414ebf2e50cbb3ae88a94e975a5052ef744bb87",
        ),
    ),
    ids=("kit-edited", "kit-restored", "fusion-authored-holdout"),
)
def TestCuboidWire(
    TmpPath: FilePath, SourcePath: str, Driver: str, Height: float, Digest: str
) -> None:
    Checkout = FilePath(__file__).resolve().parents[6]
    Source = Checkout / SourcePath
    Destination = TmpPath / "Reencoded.f3d"
    Program = (
        "from pathlib import Path; from sys import argv; "
        "from convert.adapters.Fusion import ReencodeCuboid; "
        "print(ReencodeCuboid(Path(argv[1]), Path(argv[2])))"
    )
    Command = (KPythonPath, "-B", "-c", Program, str(Source), str(Destination))
    Result = RunProcess(
        Command,
        cwd=TmpPath,
        env={**CurrentEnv, "PYTHONPATH": str(Checkout / "src")},
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert Result.returncode == 0, Result.stderr
    Encoded = Destination.read_bytes()
    assert Result.stdout.strip() == HashBytes(Encoded).hexdigest() == Digest
    assert ReadDocument(Encoded) == ReadDocument(Source.read_bytes())
    Model = OpenDocument(Encoded, source_format="fusion.f3d", strict=True)
    assert len(Model.sketches) == 1 and len(Model.bodies) == 1
    assert len(Model.feature_timeline) == 2 and len(Model.parameters) == 7
    assert any(
        Value.name == Driver and Value.value.value == Height
        for Value in Model.parameters
    )
    Refused = RunProcess(
        Command,
        cwd=TmpPath,
        env={**CurrentEnv, "PYTHONPATH": str(Checkout / "src")},
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert Refused.returncode and "FileExistsError" in Refused.stderr
    assert Destination.read_bytes() == Encoded
    NeutralPath = TmpPath / "Portable.json"
    Portable = RunFusionCli(
        TmpPath, "KitCli", "convert", str(Source), str(NeutralPath), "--json"
    )
    assert Portable.returncode == 1 and "UnqualifiedGeometry" in Portable.stderr
    assert not NeutralPath.exists()
