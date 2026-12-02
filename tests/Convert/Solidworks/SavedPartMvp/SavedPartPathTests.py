from os import environ as ProcessEnv, pathsep as EnvPathSep
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExec

from pytest import mark as TestMark

from tests.Convert.Solidworks.SavedPartMvp.SavedPartMvpTests import (
    KRepoRoot,
    KSourceFile,
)


# both fresh process entry points must reject escaped paths before touching fixtures or outputs
@TestMark.parametrize("Manual", (False, True))
@TestMark.parametrize("SourceEscape", (False, True))
@TestMark.parametrize("Traversal", (False, True))
def TestRootBounds(
    TmpPath: FilePath, Manual: bool, SourceEscape: bool, Traversal: bool
) -> None:
    Outside = FilePath(TmpPath.anchor) / "KitMustNotPublish.sldprt"
    if Traversal:
        Outside = TmpPath / ("../" * len(TmpPath.parts)) / Outside.name
    Source = Outside if SourceEscape else KSourceFile
    Target = TmpPath / "Bounded.sldprt" if SourceEscape else Outside
    Arguments = (
        ("--source", str(Source), "--target", str(Target))
        if Manual
        else (str(Source), str(Target))
    )
    Outcome = RunProcess(
        (
            PythonExec,
            "-B",
            str(
                FilePath(__file__).with_name(
                    "CheckSavedPartMvp.py" if Manual else "SavedPartMvpTests.py"
                )
            ),
            *Arguments,
        ),
        cwd=TmpPath,
        env={
            **ProcessEnv,
            "PYTHONPATH": EnvPathSep.join((str(KRepoRoot / "src"), str(KRepoRoot))),
        },
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert Outcome.returncode != 0
    assert "outside the permitted fixture roots" in Outcome.stderr
    assert not tuple(TmpPath.iterdir())
