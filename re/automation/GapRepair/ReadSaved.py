import ctypes
import json
import subprocess
import sys
from pathlib import Path


PR_SET_DUMPABLE = 4


def decode(source):
    from convert import open_document

    return open_document(
        source, source_format="solidworks.sldprt", strict=True,
        include_brep=False, include_tessellation=False,
    ).to_json(indent=None)


def single(source):
    try:
        document = decode(source)
        if decode(source) != document:
            raise ValueError("candidate reader returned inconsistent documents")
    except Exception as error:
        sys.stdout.buffer.write(json.dumps({"error": type(error).__name__}).encode())
    else:
        sys.stdout.buffer.write(document.encode("utf-8"))


def batch():
    if sys.platform == "linux" and ctypes.CDLL(None).prctl(PR_SET_DUMPABLE, 0, 0, 0, 0):
        raise RuntimeError("could not protect the replay supervisor process")
    while request := sys.stdin.buffer.read(8):
        size = int.from_bytes(request, "big")
        if len(request) != 8 or not 0 < size <= 256 * 1024 * 1024:
            raise ValueError("invalid saved archive frame size")
        # A fresh Python process keeps one candidate read from warming the next.
        with subprocess.Popen(
            [sys.executable, __file__, "--stdin-file"], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        ) as child:
            remaining = size
            while remaining:
                block = sys.stdin.buffer.read(min(remaining, 1024 * 1024))
                if not block:
                    child.kill()
                    raise ValueError("incomplete saved archive frame")
                child.stdin.write(block)
                remaining -= len(block)
            child.stdin.close()
            output = child.stdout.read(64 * 1024 * 1024)
            if len(output) >= 64 * 1024 * 1024:
                child.kill()
                raise ValueError("qualification frame exceeds the byte limit")
            if child.wait() or b"\n" in output:
                raise ValueError("qualification probe did not return a single JSON frame")
        sys.stdout.buffer.write(output + b"\n")
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    if sys.argv[1] == "--batch":
        batch()
    elif sys.argv[1] == "--stdin-file":
        single(sys.stdin.buffer.read())
    else:
        single(Path(sys.argv[1]).read_bytes())
