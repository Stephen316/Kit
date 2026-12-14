from importlib import import_module as ImportModule
from json import dumps as DumpJson
from pathlib import Path as FilePath
from sys import argv as Arguments, path as ImportPath


# the test drives the normal programme scheduler inside its own python process
def RunProgramme() -> None:
    Automation, Checkout, Output, RunMode = Arguments[1:]
    ImportPath.insert(0, Automation)
    StartProgramme = ImportModule("EncoderRoundTrip.CatalogueProgramme").main
    Result = StartProgramme(
        FilePath(Checkout),
        FilePath(Output),
        3600,
        ["--catalogue", "fixture"],
        RunMode == "resume",
        False,
        False,
        repair={
            "image": "sha256:" + "a" * 64,
            "modules": [
                "src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"
            ],
            "guidance": "Investigate the unresolved rule from the grouped evidence.",
            "max_calls": 1,
        },
    )
    print(DumpJson(Result))


if __name__ == "__main__":
    RunProgramme()
