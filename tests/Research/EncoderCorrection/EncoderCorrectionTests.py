from json import dumps as DumpJson
from json import loads as LoadJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExec


# saved failure intake must reject stale authorization before any model or native process can start
def CheckStale(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    ResultPath = TmpPath / "Failure.json"
    PlanPath = TmpPath / "Plan.json"
    _ = ResultPath.write_text(DumpJson({"status": "failed"}), encoding="utf-8")
    _ = PlanPath.write_text(
        DumpJson({"schema": 1, "base": "0" * 40, "repairs": []}), encoding="utf-8"
    )
    Outcome = RunProcess(
        [
            PythonExec,
            "-I",
            "-B",
            str(RootPath / "re/automation/EncoderRoundTrip/CodecCorrection.py"),
            "--result",
            str(ResultPath),
            "--plan",
            str(PlanPath),
            "--output",
            str(TmpPath / "Correction"),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert Outcome.returncode != 0
    assert "approved source revision" in Outcome.stderr
    assert not (TmpPath / "Correction").exists()


# successful round trips must never consume correction authorization or spend a model request
def CheckSuccess(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    ResultPath = TmpPath / "Success.json"
    _ = ResultPath.write_text(DumpJson({"status": "passed"}), encoding="utf-8")
    Outcome = RunProcess(
        [
            PythonExec,
            "-I",
            "-B",
            str(RootPath / "re/automation/EncoderRoundTrip/CodecCorrection.py"),
            "--result",
            str(ResultPath),
            "--plan",
            str(TmpPath / "AbsentPlan.json"),
            "--output",
            str(TmpPath / "Correction"),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert Outcome.returncode == 0, Outcome.stdout + Outcome.stderr
    assert LoadJson(Outcome.stdout) == {"status": "not_needed"}
    assert not (TmpPath / "Correction").exists()


# a failed native batch cannot activate any candidate through the deployment evidence gate
def CheckNative(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    _ = (TmpPath / "BatchResult.json").write_text(
        DumpJson({"status": "failed", "requested_trials": 2, "trials": []}),
        encoding="utf-8",
    )
    Outcome = RunProcess(
        [
            PythonExec,
            "-I",
            "-B",
            str(RootPath / "re/automation/EncoderRoundTrip/CandidateDeployment.py"),
            "--check-native",
            str(TmpPath),
            "--revision",
            "0" * 40,
            "--trials",
            "2",
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert Outcome.returncode != 0
    assert "complete native trial plan" in Outcome.stderr
    assert not (TmpPath / "ActiveCandidate.json").exists()


# correction setup errors must preserve the real public round trip failure and its exit status
def CheckFailure(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    SourcePath = TmpPath / "Invalid.SLDPRT"
    PlanPath = TmpPath / "Stale.json"
    _ = SourcePath.write_bytes(b"invalid native input")
    _ = PlanPath.write_text(
        DumpJson({"schema": 1, "base": "0" * 40, "repairs": []}), encoding="utf-8"
    )
    Outcome = RunProcess(
        [
            PythonExec,
            "-I",
            "-B",
            str(RootPath / "re/automation/EncoderRoundTrip/Command.py"),
            "--root",
            str(RootPath),
            "run",
            "--application",
            "solidworks",
            "--source",
            str(SourcePath),
            "--output",
            str(TmpPath / "RoundTrip"),
            "--depth-mm",
            "12.31",
            "--codec-repair-plan",
            str(PlanPath),
        ],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert Outcome.returncode == 3, Outcome.stdout + Outcome.stderr
    ReportValue = LoadJson(Outcome.stdout)
    assert ReportValue["status"] == "incomplete"
    assert ReportValue["source"]["status"] in {"rejected", "failed"}
    assert ReportValue["codec_correction"]["status"] == "blocked"
    assert "approved source revision" in ReportValue["codec_correction"]["error"]
    assert (TmpPath / "RoundTrip" / "manifest.json").exists()


# native schema evidence must traverse the actual supervisor and durable inference receipt gate
def CheckCarriers(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    Outcome = RunProcess(
        [
            PythonExec,
            "-B",
            str(RootPath / "re/automation/EncoderRoundTrip/FailureInference.py"),
            "--failure",
            str(
                RootPath
                / "re/automation/Acceptance/ReaderWriterCorrection20261207/SavedEditFailure.json"
            ),
            "--feature",
            "solidworks:saved-carrier-dispatch",
            "--scope",
            "solidworks-saved-carrier-dispatch",
            "--directory",
            str(TmpPath / "Inference"),
        ],
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    ReportValue = LoadJson((TmpPath / "Inference" / "Result.json").read_text())
    assert ReportValue["status"] in {"completed", "blocked"}, (
        Outcome.stdout + Outcome.stderr
    )
    assert ReportValue["model_execution"] is False
    assert ReportValue["native_execution"] is False
    if ReportValue["status"] == "completed":
        assert Outcome.returncode == 0, Outcome.stderr
        assert ReportValue["scope"] == "solidworks-saved-carrier-dispatch"
    else:
        assert "no unresolved fully traced carrier dispatch" in ReportValue["reason"]


# accepted live continuation evidence must pass the native verifier in a fresh process
def CheckLiveProof() -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    Outcome = RunProcess(
        [
            PythonExec,
            "-I",
            "-B",
            str(RootPath / "re/automation/EncoderRoundTrip/CandidateDeployment.py"),
            "--check-native",
            str(
                RootPath
                / "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002"
            ),
            "--revision",
            "a6ac5b3cbb930fcf7fb70325662e823e04ca99a6",
            "--trials",
            "2",
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert Outcome.returncode == 0, Outcome.stdout + Outcome.stderr
    ReportValue = LoadJson(Outcome.stdout)
    assert (
        ReportValue["batch_sha256"]
        == "3789e62b754457ebcf89a2e895285f336f1554d32f203599f7dc4f217d73a354"
    )
