import json as JsonCodec
import os as OsLayer
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe


# full native stream decoding must preserve exact move values and refuse uncertain cross record bindings
def CheckMoveMetric(TmpPath: FilePath) -> None:
    Modes = [
        "valid",
        "distinct",
        "duplicate_xml",
        "duplicate_scalar",
        "identity",
        "display_role",
        "wrong_round",
        "foreign_owner",
        "owner",
        "family",
        "unit",
        "precision",
        "nonfinite",
    ]
    InputPath = TmpPath / "Modes.json"
    _ = InputPath.write_text(JsonCodec.dumps(Modes), encoding="utf-8")
    RootPath = FilePath(__file__).resolve().parents[5]
    Environment = dict(OsLayer.environ)
    Environment["PYTHONPATH"] = OsLayer.pathsep.join(
        (str(RootPath / "src"), str(RootPath))
    )
    Process = RunProcess(
        [PythonExe, "-B", str(FilePath(__file__).with_name("MetricProcess.py"))],
        cwd=TmpPath,
        env=Environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    Reports = JsonCodec.loads(Process.stdout)
    assert set(Reports) == set(Modes)
    for ModeName in Modes:
        Dimensions = [
            Dimension
            for Dimension in Reports[ModeName]["dimensions"]
            if Dimension["name"] == "D1"
        ]
        assert Dimensions
        if ModeName in {"valid", "distinct"}:
            Expected = 13.125 if ModeName == "valid" else 13.375
            assert len(Dimensions) == 1
            assert Dimensions[0]["value_mm"] == Expected
            assert Dimensions[0]["native_value"] == Expected / 1000
            assert Dimensions[0]["native_offset"] is not None
            assert (
                Dimensions[0]["native_stream"] == "Contents/Config-0-ResolvedFeatures"
            )
            assert Dimensions[0]["source_text"] == (
                "13.13" if ModeName == "valid" else "13.38"
            )
        else:
            assert all(
                Dimension["native_offset"] is None for Dimension in Dimensions
            ), (ModeName, Dimensions)
