# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path
import sys

# direct execution preserves the existing research import boundary
KAuthoring = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KAuthoring), str(KAuthoring.parents[1])]

from ExposureStore import ExposureStore
from FreezeRules import FreezeRules
from VerifyRules import VerifyRules


# a separate gate can be deployed without changing capture or supervisor ownership
def Main():
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("store", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    freeze = commands.add_parser("freeze", allow_abbrev=False)
    freeze.add_argument("config", type=Path)
    verify = commands.add_parser("verify", allow_abbrev=False)
    verify.add_argument("baseline")
    verify.add_argument("snapshot", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.store.is_dir() or args.output.exists() or args.output.is_symlink():
        parser.error("use an existing evidence store and an unused report path")
    with closing(ExposureStore(args.store.resolve() / "Exposure.sqlite3")) as store:
        result = (FreezeRules(args.config, store) if args.command == "freeze" else
                  VerifyRules(store, args.baseline, args.snapshot, args.store.resolve()))
    with args.output.open("x", encoding="utf-8") as target:
        json.dump(result, target, indent=2, sort_keys=True, allow_nan=False)
        target.write("\n")
    print(json.dumps(dict(status=result["status"], baseline=result["baseline"])))
    return 3 if result["status"] == "held" else 0


if __name__ == "__main__":
    sys.exit(Main())
