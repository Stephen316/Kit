from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath

from pytest import mark as TestMark

from tests.CliResearch.Defaults.PresetFiles import PresetFiles
from tests.CliResearch.Defaults.ShortcutCli import ShortcutCli


# the installed command must pass programme arguments to a trusted downstream process
@TestMark.parametrize(
    ("Arguments", "ExplicitRoot"),
    (
        ((), True),
        (("--catalogue", "catalog.json", "--directory", "test output"), True),
        (
            (
                "--programme",
                "--catalogue",
                "catalog.json",
                "--directory",
                "test output",
            ),
            True,
        ),
        (("--programme", "--directory", "test output", "--pause"), True),
        (("--directory", "test output", "--stop"), False),
        (
            (
                "--source=source part.sldprt",
                "--depth-mm",
                "4",
                "--output",
                "test output",
            ),
            True,
        ),
        (
            (
                "--source=source part.sldprt",
                "--template",
                "part template.prtdot",
                "--depth-mm",
                "4",
                "--output",
                "test output",
                "--workers",
                "6",
            ),
            False,
        ),
        (
            (
                "--retry-from=retained batch",
                "--retry-sha256",
                "a" * 64,
                "--output",
                "retry output",
            ),
            False,
        ),
    ),
)
def CheckProgramme(
    TmpPath: FilePath, Arguments: tuple[str, ...], ExplicitRoot: bool
) -> None:
    ConfigPath, Checkout = PresetFiles(TmpPath)
    ScriptPath = Checkout / "re/automation/EncoderRoundTrip/Programme.py"
    ScriptPath.parent.mkdir()
    _ = ScriptPath.write_text(
        "import json, sys\nprint(json.dumps(sys.argv[1:]))\nraise SystemExit(7)\n",
        encoding="utf-8",
    )
    RootArgs = ("--root", str(Checkout)) if ExplicitRoot else ()
    Reply = ShortcutCli(TmpPath, ConfigPath, "run", *RootArgs, "solidworks", *Arguments)
    assert Reply.returncode == 7, Reply.stderr
    assert LoadJson(Reply.stdout) == ["--root", str(Checkout), *Arguments]
    assert not (TmpPath / "run outputs").exists()


# older trusted checkouts retain their catalogue parser and receive their original arguments
def CheckOldRouter(TmpPath: FilePath) -> None:
    ConfigPath, Checkout = PresetFiles(TmpPath)
    ScriptPath = Checkout / "re/automation/InferenceGrid/RunFeatureCatalogue.py"
    _ = ScriptPath.write_text(
        "import json, sys\nprint(json.dumps(sys.argv[1:]))\nraise SystemExit(7)\n",
        encoding="utf-8",
    )
    Arguments = ("--source", "legacy sample", "--depth-mm", "4")
    Reply = ShortcutCli(
        TmpPath, ConfigPath, "run", "--root", str(Checkout), "solidworks", *Arguments
    )
    assert Reply.returncode == 7, Reply.stderr
    assert LoadJson(Reply.stdout) == [*Arguments, "--batch-format", "solidworks"]


# desktop commands must reach the real programme validation before resolving files or launching cad
@TestMark.parametrize(
    "TrialArgs",
    (("--depth-mm", "4"), ("--retry-from", "sealed batch", "--retry-sha256", "a" * 64)),
)
def CheckDeskRoute(TmpPath: FilePath, TrialArgs: tuple[str, ...]) -> None:
    ConfigPath, _ = PresetFiles(TmpPath)
    ActualRoot = FilePath(__file__).resolve().parents[3]
    SavedConfig = LoadJson(ConfigPath.read_text(encoding="utf-8"))
    SavedConfig["formats"]["solidworks"]["root"] = str(ActualRoot)
    _ = ConfigPath.write_text(DumpJson(SavedConfig), encoding="utf-8")
    OutputPath = TmpPath / "desktop output"
    Reply = ShortcutCli(
        TmpPath,
        ConfigPath,
        "run",
        "solidworks",
        "--source",
        str(TmpPath / "source part.sldprt"),
        "--template",
        str(TmpPath / "part template.prtdot"),
        "--output",
        str(OutputPath),
        "--builder-workers",
        "33",
        *TrialArgs,
    )
    assert Reply.returncode == 1, Reply.stderr
    assert "--builder-workers must be between 1 and 32" in Reply.stderr
    assert not OutputPath.exists()
    assert not (TmpPath / "run outputs").exists()
