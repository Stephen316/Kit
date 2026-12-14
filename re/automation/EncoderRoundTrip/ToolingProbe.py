import json
import sys

sys.path.insert(0, "/kit/re/automation")


def parse_one(raw):
    from InferenceGrid.Authoring.NativeReport import ParseNativeReport
    try:
        result = {"status": "parsed", "report": ParseNativeReport(raw)}
    except Exception:
        result = {"status": "rejected"}
    sys.stdout.buffer.write(json.dumps(result, allow_nan=False).encode())


def main():
    import subprocess

    if sys.argv[1] == "--stdin-file":
        parse_one(sys.stdin.buffer.read(16 * 1024 * 1024 + 1))
        return
    while header := sys.stdin.buffer.read(8):
        size = int.from_bytes(header, "big")
        if len(header) != 8 or not 0 < size <= 17 * 1024 * 1024:
            raise ValueError("invalid report frame")
        raw = sys.stdin.buffer.read(size)
        if len(raw) != size:
            raise ValueError("incomplete report frame")
        output = subprocess.check_output([sys.executable, __file__, "--stdin-file"], input=raw, timeout=100)
        if len(output) > 64 * 1024 * 1024 or b"\n" in output:
            raise ValueError("invalid parsed report frame")
        sys.stdout.buffer.write(output + b"\n")
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
