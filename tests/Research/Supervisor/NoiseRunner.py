import json as JsonCodec
import os as OsLayer
import sys as System
import time as TimeClock
from tests.Research.Supervisor.SessionRoot import SessionRoot


# both output streams need real pressure to expose unbounded capture or pipe stalls
def WriteNoise() -> None:
    SessionPath = SessionRoot(System.argv[1])
    for StreamId in (1, 2):
        Content = b"x" * 2097152
        while Content:
            Content = Content[OsLayer.write(StreamId, Content) :]
    (SessionPath / "logs-ready").touch()
    UntilTime = TimeClock.monotonic() + 40
    while not (SessionPath / "logs-observed").exists():
        if TimeClock.monotonic() >= UntilTime:
            raise TimeoutError("parent did not inspect saturated logs")
        TimeClock.sleep(0.05)
    ResultInfo: dict[str, object] = {
        "outcome": "completed",
        "reason": "noise finished",
        "records": {"count": 1, "inputs": [], "tokenless": True},
    }
    _ = (SessionPath / "result.json").write_text(
        JsonCodec.dumps(ResultInfo), encoding="utf-8"
    )


if __name__ == "__main__":
    WriteNoise()
