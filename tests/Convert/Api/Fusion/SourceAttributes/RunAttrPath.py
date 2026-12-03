from pathlib import Path as FilePath
from subprocess import CompletedProcess, run as RunProcess
from sys import executable as KPythonPath


# separate command processes ensure a shared writer guard protects both public entry points
def RunAttrPath(
    EntryName: str, Source: FilePath, Target: FilePath, FormatId: str
) -> CompletedProcess[str]:
    Arguments: tuple[str, ...]
    if EntryName == "sdk":
        Arguments = (
            str(FilePath(__file__).with_name("RunAttrSdk.py")),
            FormatId,
        )
    else:
        Arguments = (
            "-m",
            EntryName,
            "convert",
            str(Source),
            str(Target),
            "--from",
            "interchange.json",
            "--to",
            FormatId,
            "--overwrite",
            "--json",
        )
    return RunProcess(
        (KPythonPath, *Arguments),
        cwd=Source.parent,
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
