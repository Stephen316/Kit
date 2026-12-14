import argparse
import json
from pathlib import Path


REQUIRED_METADATA = ("pyproject.toml", "uv.lock")


def require_metadata(root):
    root = Path(root).resolve(strict=True)
    missing = []
    for name in REQUIRED_METADATA:
        path = root / name
        try:
            if path.is_symlink() or not path.is_file() or not path.read_bytes():
                missing.append(name)
        except OSError:
            missing.append(name)
    if missing:
        raise ValueError(
            "incomplete research runtime: missing, unreadable, empty or linked metadata: "
            + ", ".join(missing)
            + "; include these paths in the sparse checkout and restore their pinned Git bytes before launching work"
        )
    return {"root": str(root), "metadata": list(REQUIRED_METADATA), "status": "ready"}


def main():
    parser = argparse.ArgumentParser(description="Check decoder fingerprint metadata before research dispatch")
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = require_metadata(args.root)
    except (OSError, ValueError) as error:
        parser.exit(2, str(error) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
