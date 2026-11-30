import json as JsonTools
import os as OsTools
import sys as SysTools
import time as TimeTools
from pathlib import Path


# fixture report writes require exact supported destinations without command line path construction
def WriteReport() -> None:
    for Attempt in range(2):
        if (
            SysTools.argv[SysTools.argv.index("--output-last-message") + 1]
            == f"/output/Report-{Attempt}.json"
        ):
            _ = Path(f"ReviewOutput/Report-{Attempt}.json").write_text(
                '{"complete":false}'
            )
            return
    raise ValueError("Unexpected fixture report destination")


# a process transport fixture exercises production capture without a model account or docker daemon
def ReplayDocker() -> None:
    if SysTools.argv[1] == "stop":
        return
    assert "--json" in SysTools.argv
    assert "--output-schema" in SysTools.argv
    assert SysTools.argv[SysTools.argv.index("--model") + 1] == "gpt-6.1-terra"
    if "resume" in SysTools.argv:
        assert (
            SysTools.argv[SysTools.argv.index("resume") + 1]
            == "11111111-1111-1111-1111-111111111111"
        )
    CaseName = OsTools.environ["KIT_DIAGNOSTIC_CASE"]
    if CaseName == "progress" and "resume" in SysTools.argv:
        with Path("ReviewCoverage/Reads.jsonl").open("a") as Ledger:
            _ = Ledger.write(
                JsonTools.dumps(
                    {"id": "second", "start": 10, "end": 20, "sha256": "b" * 64}
                )
                + "\n"
            )
    PayloadMarker = "fixture credential must never survive"
    Events = [
        {
            "type": "thread.started",
            "thread_id": (
                "22222222-2222-2222-2222-222222222222"
                if CaseName == "mismatch" and "resume" in SysTools.argv
                else "11111111-1111-1111-1111-111111111111"
            ),
        },
        {"type": "turn.started", "token": PayloadMarker},
        {
            "type": "item.completed",
            "item": {
                "type": "mcp_tool_call",
                "server": PayloadMarker,
                "tool": PayloadMarker,
                "arguments": {"authorization": PayloadMarker},
                "result": PayloadMarker,
                "status": "completed",
            },
        },
        {"type": PayloadMarker, "message": PayloadMarker},
        {
            "type": "item.completed",
            "item": {"type": "agent_message", "text": PayloadMarker},
        },
    ]
    if CaseName == "failure":
        Events += [{"type": "turn.failed", "error": {"message": PayloadMarker}}]
    elif CaseName != "timeout":
        Events += [
            {
                "type": "turn.completed",
                "usage": {
                    "input_tokens": 17,
                    "cached_input_tokens": 3,
                    "output_tokens": 9,
                    "reasoning_output_tokens": 4,
                    "token": PayloadMarker,
                },
            }
        ]
        WriteReport()
    for Event in Events:
        print(JsonTools.dumps(Event), flush=True)
    if CaseName == "oversized":
        print(PayloadMarker + "x" * 1048576, flush=True)
    if CaseName == "malformed":
        print("invalid json " + PayloadMarker, flush=True)
    print(PayloadMarker, file=SysTools.stderr, flush=True)
    if CaseName == "timeout":
        TimeTools.sleep(30)
    if CaseName == "failure":
        raise SystemExit(7)


if __name__ == "__main__":
    ReplayDocker()
