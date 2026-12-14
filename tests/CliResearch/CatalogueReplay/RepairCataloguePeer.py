from argparse import ArgumentParser
from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath
from shutil import copytree as CopyTree


# an independent child publishes the real saved receipts without invoking licensed software
def PublishReport() -> None:
    Parser = ArgumentParser()
    _ = Parser.add_argument("--directory", required=True, type=FilePath)
    Options, _ = Parser.parse_known_args()
    FixturePath = FilePath(__file__).resolve().parents[4]
    Catalogue = FixturePath / "Programme" / "Catalogue"
    assert Options.directory == Catalogue
    with (FixturePath / "Calls.log").open("a", encoding="utf-8") as Trace:
        _ = Trace.write("catalogue-child\n")
    _ = CopyTree(FixturePath / "Capture", Catalogue)
    _ = (Catalogue / "AuthoringRun.json").write_text("{}", encoding="utf-8")
    ResultPath = Catalogue / "CatalogueResult.json"
    Report = LoadJson(ResultPath.read_bytes())
    Report["samples"]["pending"] = {
        "status": "queued",
        "native_verified": False,
        "jobs": [{"id": "future", "state": "queued"}],
    }
    _ = ResultPath.write_text(DumpJson(Report), encoding="utf-8")
    print(DumpJson({**Report, "result": str(ResultPath)}))


if __name__ == "__main__":
    PublishReport()
    raise SystemExit(2)
