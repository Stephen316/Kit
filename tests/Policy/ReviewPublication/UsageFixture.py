import json as JsonTools
from pathlib import Path


# isolated client and trace fixtures exercise real process accounting without account model calls
def UsageFixture(WorkPath: Path, CaseName: str) -> Path:
    UsageData = {
        "input_tokens": 100,
        "cached_input_tokens": 80,
        "output_tokens": 12,
        "reasoning_output_tokens": 4,
    }
    if CaseName == "invalid":
        UsageData["input_tokens"] = -1
    Events: list[dict[str, object]] = [
        {"type": "thread.started", "thread_id": "12345678-1234-1234-1234-123456789abc"},
        {"type": "item.completed", "item": {"text": "private account sentinel"}},
        {"type": "turn.completed", "usage": UsageData},
    ]
    if CaseName == "livebudget":
        TracePath = WorkPath / "ReviewAuth/sessions"
        TracePath.mkdir(parents=True)
        TraceData = {**UsageData, "input_tokens": 300000}
        _ = (TracePath / "Trace.jsonl").write_text(
            JsonTools.dumps(
                {
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {"total_token_usage": TraceData},
                    },
                }
            )
            + "\n"
        )
        DockerPath = WorkPath / "docker"
        _ = DockerPath.write_text("#!/bin/sh\nexit 0\n")
        DockerPath.chmod(0o700)
    Producer = WorkPath / "Client.py"
    _ = Producer.write_text(
        "import sys\nsys.stdout.write("
        + repr(
            "\n".join(JsonTools.dumps(Event) for Event in Events)
            + ("" if CaseName == "truncated" else "\n")
        )
        + ")\nsys.exit("
        + ("1" if CaseName == "failed" else "0")
        + ")\n"
    )
    if CaseName == "livebudget":
        _ = Producer.write_text("import time\ntime.sleep(30)\n")
    return Producer
