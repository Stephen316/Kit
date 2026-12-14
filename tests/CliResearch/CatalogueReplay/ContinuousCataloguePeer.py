from argparse import ArgumentParser
from json import dumps as DumpJson, loads as LoadJson
from os import environ as ProcessEnvironment
from pathlib import Path as FilePath
from shutil import copytree as CopyTree
from time import monotonic as ClockTime, sleep as SleepFor


# native progress must remain independent while a provider process waits for new capture evidence
def PublishReport() -> None:
    Parser = ArgumentParser()
    _ = Parser.add_argument("--directory", required=True, type=FilePath)
    Options, _ = Parser.parse_known_args()
    FixturePath = FilePath(__file__).resolve().parents[4]
    Catalogue = Options.directory
    ResultPath = Catalogue / "CatalogueResult.json"
    IsResume = ResultPath.exists()
    with (FixturePath / "Calls.log").open("a", encoding="utf-8") as Trace:
        _ = Trace.write("catalogue-child\n")
    if not IsResume:
        _ = CopyTree(FixturePath / "Capture", Catalogue)
        _ = (Catalogue / "AuthoringRun.json").write_text("{}", encoding="utf-8")
    else:
        WaitForModel(FixturePath)
        if (
            ProcessEnvironment.get("KIT_CAPTURE_PRIORITY_PAUSE")
            and not (FixturePath / "NativeSecond.json").exists()
        ):
            _ = (FixturePath / "Programme/ProgrammeCatalogueControl.json").write_text(
                DumpJson({"action": "pause"}), encoding="utf-8"
            )
        _ = (FixturePath / "NativeSecond.json").write_text("{}", encoding="utf-8")
    Report = LoadJson(ResultPath.read_bytes())
    for SampleValue in Report["samples"].values():
        for JobValue in SampleValue["jobs"]:
            if JobValue["kind"] == "catalogue.decode":
                JobValue["state"] = "failed"
    Report["samples"]["pending"] = {
        "status": "queued" if not IsResume else "rejected",
        "native_verified": False,
        "jobs": [
            {
                "id": "future",
                "kind": "capture.catalogue.solidworks.batch",
                "state": "queued" if not IsResume else "rejected",
            }
        ],
    }
    if ProcessEnvironment.get("KIT_CAPTURE_PRIORITY_READER_FAILURE"):
        Report.update(ReaderFailure(Catalogue))
    if (
        ProcessEnvironment.get("KIT_CAPTURE_PRIORITY_PAUSE")
        and (FixturePath / "NativeSecond.json").exists()
    ):
        Report["status"] = "paused"
    _ = ResultPath.write_text(DumpJson(Report), encoding="utf-8")
    print(DumpJson({**Report, "result": str(ResultPath)}))


# reader lifetime failures must publish the same report through the actual native protocol child
def ReaderFailure(Catalogue: FilePath) -> dict[str, object]:
    Failures = [
        {
            "stage": "Authoring",
            "reason": "resident reader lifetime failed; inspect SolidworksReaderSession.json",
        }
    ]
    _ = (Catalogue / "SolidworksReaderSession.json").write_text(
        DumpJson(
            {
                "status": "ready",
                "returncode": 0,
                "memory_failure": None,
                "cancelled": None,
                "failures": [
                    (
                        "unclassified reader failure"
                        if ProcessEnvironment.get(
                            "KIT_CAPTURE_PRIORITY_UNKNOWN_FAILURE"
                        )
                        else "inference metadata exceeds its structural limit"
                    )
                ],
            }
        ),
        encoding="utf-8",
    )
    return {"status": "failed", "supervisor_failures": Failures}


# the independent native process must observe a real provider invocation before releasing its control signal
def WaitForModel(FixturePath: FilePath) -> None:
    Deadline = ClockTime() + 60
    while (
        "codex"
        not in (FixturePath / "Calls.log").read_text(encoding="utf-8").splitlines()
    ):
        if ClockTime() >= Deadline:
            raise RuntimeError("provider never overlapped the native child")
        SleepFor(0.02)


if __name__ == "__main__":
    PublishReport()

    # a graceful protocol pause publishes its paused report through the normal nonfailure exit
    KPaused = (
        ProcessEnvironment.get("KIT_CAPTURE_PRIORITY_PAUSE")
        and (FilePath(__file__).resolve().parents[4] / "NativeSecond.json").exists()
    )
    raise SystemExit(
        2
        if KPaused
        else 1 if ProcessEnvironment.get("KIT_CAPTURE_PRIORITY_READER_FAILURE") else 2
    )
