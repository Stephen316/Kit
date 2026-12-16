# SPDX-License-Identifier: MIT
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [
    str(ROOT / "re/automation"),
    str(ROOT / "re/automation/InferenceGrid/Authoring"),
]
from ReplayRetained import Pin
from OperationFields import Require
from InferenceGrid.Authoring.Mirror.VerifyRetained import Audit, Offline


def Project(config, source):
    settings = json.loads(config.read_bytes())
    reader = Path(settings["reader"]).resolve(strict=True)
    Require(Pin(reader) == settings["pins"]["reader"], "wrong retained SDK")
    sys.path.insert(0, str(reader / "src"))
    import convert

    Require(
        Path(convert.__file__).resolve().is_relative_to(reader / "src"),
        "wrong loaded SDK",
    )
    from InferenceGrid.Authoring.Mirror.Decode import Decode

    sys.addaudithook(Audit)
    raw = source.read_bytes()
    result = Offline(Decode, raw)
    Require(result == Offline(Decode, raw), "mirror source read changed")
    Require(Pin(reader) == settings["pins"]["reader"], "retained SDK changed")
    return dict(result, reader_revision=settings["pins"]["reader"])


if __name__ == "__main__":
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("config", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(Project(args.config, args.source), sort_keys=True, allow_nan=False)
    )
