from argparse import ArgumentParser
from hashlib import sha256
from json import dumps, loads
from pathlib import Path


# handoff tests need a separate pinned verifier process without claiming native cad measurements
def MainProof() -> None:
    Parser = ArgumentParser()
    _ = Parser.add_argument("--check-native", type=Path, required=True)
    _ = Parser.add_argument("--revision", required=True)
    _ = Parser.add_argument("--trials", type=int, required=True)
    Options = Parser.parse_args()
    BatchPath = Options.check_native / "BatchResult.json"
    Report = loads(BatchPath.read_bytes())
    assert Report["transport_only"] is True
    assert len(Report["trials"]) == Options.trials
    print(
        dumps(
            {
                "batch_sha256": sha256(BatchPath.read_bytes()).hexdigest(),
                "native_reports": {},
            }
        )
    )


if __name__ == "__main__":
    MainProof()
