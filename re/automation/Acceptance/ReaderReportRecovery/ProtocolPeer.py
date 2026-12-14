import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    home = Path(os.environ["KIT_TOOLING_PEER"])
    if os.environ["KIT_TOOLING_PROGRAM"] == "codex":
        prompt = sys.stdin.read()
        packet = json.loads(prompt.split("\n", 1)[1])
        assert "research_reader_tooling_failure" in prompt
        assert str(home.parent) not in prompt
        assert list(packet["sources"]) == ["re/automation/InferenceGrid/Authoring/NativeReport.py"]
        with (home / "Calls.txt").open("a") as trace:
            trace.write("codex\n")
        output = Path(sys.argv[sys.argv.index("--output-last-message") + 1])
        output.write_bytes((home / "Answer.json").read_bytes())
        return
    if sys.argv[1:3] == ["image", "inspect"]:
        print(sys.argv[-1])
        return
    if sys.argv[1] == "rm":
        return
    assert {"--network=none", "--read-only", "--cap-drop=ALL", "--user=65534:65534", "--pids-limit=2"} <= set(sys.argv)
    mounts = {}
    for index, value in enumerate(sys.argv):
        if value == "--volume":
            outside, inside, mode = sys.argv[index + 1].rsplit(":", 2)
            assert mode == "ro"
            mounts[inside] = outside
    with TemporaryDirectory() as temporary:
        probe = Path(temporary) / "Probe.py"
        probe.write_text(Path(mounts["/probe.py"]).read_text().replace("/kit/re/automation", mounts["/kit"] + "/re/automation"))
        reply = subprocess.run([sys.executable, str(probe), "--batch"],
                               stdin=sys.stdin.buffer, stdout=sys.stdout.buffer, stderr=sys.stderr.buffer)
        raise SystemExit(reply.returncode)


if __name__ == "__main__":
    main()
