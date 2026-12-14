from argparse import ArgumentParser
from json import dumps
from pathlib import Path
from time import sleep


# controller coverage needs a real child process without launching a licensed application
def MainWorker() -> int:
    Parser = ArgumentParser()
    _ = Parser.add_argument("--output", type=Path, required=True)
    _ = Parser.add_argument("--contract-status", default="passed")
    _ = Parser.add_argument("--contract-delay", type=float, default=0)
    _ = Parser.add_argument("--contract-correction", action="store_true")
    _ = Parser.add_argument("--contract-accepted", action="store_true")
    _ = Parser.add_argument("--contract-fail-first", action="store_true")
    Options, _ = Parser.parse_known_args()
    StatusValue = (
        "failed"
        if Options.contract_fail_first and Options.output.name == "Batch000001"
        else Options.contract_status
    )
    Options.output.mkdir()
    _ = (Options.output / "Started.json").write_text("{}", encoding="utf-8")
    sleep(Options.contract_delay)
    _ = (Options.output / "BatchResult.json").write_text(
        dumps({"status": StatusValue}), encoding="utf-8"
    )
    if Options.contract_correction:
        RepairPath = Options.output / "CodecCorrection"
        RepairPath.mkdir()
        _ = (RepairPath / "Result.json").write_text(
            dumps(
                {
                    "status": (
                        "completed"
                        if Options.contract_accepted
                        else "awaiting_native_acceptance"
                    ),
                    "native_acceptance": (
                        "established"
                        if Options.contract_accepted
                        else "not_established"
                    ),
                }
            ),
            encoding="utf-8",
        )
    return 0 if StatusValue == "passed" else 3


if __name__ == "__main__":
    raise SystemExit(MainWorker())
