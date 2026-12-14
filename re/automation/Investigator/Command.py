import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src"), str(ROOT / "Cli")]

from Investigator.Run import run
from Investigator.Runtime import RuntimeNotReady
from Investigator.Storage import read, record, now, digest
from Processes import process_start


def main():
    parser = argparse.ArgumentParser(description="Persistent typed tool research investigator", allow_abbrev=False)
    parser.add_argument("--config", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    running = commands.add_parser("run")
    running.add_argument("--steps", type=int)
    running.add_argument("--upgrade-from")
    running.add_argument("--admit-loader")
    running.add_argument("--admit-retained")
    running.add_argument("--admit-objective")
    running.add_argument("--admit-repairs")
    commands.add_parser("status")
    commands.add_parser("pause")
    commands.add_parser("resume")
    args = parser.parse_args()
    try:
        if args.command == "run":
            if args.steps is not None and args.steps < 1:
                raise ValueError("steps must be positive")
            result = run(args.config, ROOT, steps=args.steps, upgrade_from=args.upgrade_from, admit_loader=args.admit_loader, admit_retained=args.admit_retained, admit_objective=args.admit_objective, admit_repairs=args.admit_repairs)
        else:
            directory = Path(read(args.config)["directory"])
            if args.command == "pause":
                record(directory / "Pause.json", {"requested_at": now()})
                result = {"status": "pause_requested"}
            elif args.command == "resume":
                record(directory / "Resume.json", {"pause_sha256": digest(read(directory / "Pause.json")), "requested_at": now()})
                result = {"status": "resume_authorized", "action": "run again with the same configuration"}
            else:
                result = read(directory / "Status.json")
                result["process_alive"] = process_start(result["pid"], live=True) == result["process_start"]
        print(json.dumps(result), flush=True)
        return 0
    except RuntimeNotReady as error:
        print("investigator runtime unavailable: " + error.component, file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError) as error:
        print("investigator refused: " + type(error).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
