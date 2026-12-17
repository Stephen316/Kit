import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from InferenceGrid.Authoring.AuthorConfig import AuthorConfig
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from Records import read_record


def main():
    parser = argparse.ArgumentParser(description="Prepare a separate existing authoring supervisor for parent-only SketchIdentity dispatch; never launch native code")
    parser.add_argument("--host", required=True, type=Path)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[4]
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError("new isolated run outside checkout required")
    host = read_record(args.host)
    if host.get("verification_mode") != "fresh_process" or host.get("desktop_workers") or host.get("routine_queue"):
        raise ValueError("single fresh-process host required")
    seconds = host.get("phase_seconds", 600)
    if type(seconds) is not int or not 1 <= seconds <= 600:
        raise ValueError("native phase must be bounded by 600 seconds")
    ReadSolidPins(args.revision, root)
    output.mkdir(parents=True, mode=0o700)
    config, resources = AuthorConfig(output, root, 1, None, args.host.resolve(strict=True))
    print(json.dumps({"supervisor": str(config), "resource": resources["solidworks"], "native_executed": False}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"error_class": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
