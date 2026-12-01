import json as JsonTools
from pathlib import Path

from ObjectMap import ObjectMap


# provider counters can stop a running review without copying private session text into artifacts
def ReadTrace() -> dict[str, int] | None:
    TracePaths = [
        TracePath
        for TracePath in Path("ReviewAuth/sessions").rglob("*.jsonl")
        if not TracePath.is_symlink()
    ]
    if not TracePaths:
        return None
    TracePath = max(
        (TracePath.stat().st_mtime_ns, TracePath) for TracePath in TracePaths
    )[1]
    with TracePath.open("rb") as TraceFile:
        TraceFile.seek(max(0, TracePath.stat().st_size - 1048576))
        TraceLines = TraceFile.read(1048576).splitlines(keepends=True)
    for TraceLine in reversed(TraceLines):
        if not TraceLine.endswith(b"\n"):
            continue
        try:
            Event = ObjectMap(JsonTools.loads(TraceLine))
            Payload = ObjectMap(Event.get("payload", {}))
            if (
                Event.get("type") != "event_msg"
                or Payload.get("type") != "token_count"
                or not Payload.get("info")
            ):
                continue
            UsageData = ObjectMap(ObjectMap(Payload["info"])["total_token_usage"])
            Counts: dict[str, int] = {}
            for FieldName in (
                "input_tokens",
                "cached_input_tokens",
                "output_tokens",
                "reasoning_output_tokens",
            ):
                TokenCount = UsageData[FieldName]
                if type(TokenCount) is not int or TokenCount < 0:
                    raise ValueError("Invalid live usage counter")
                Counts[FieldName] = TokenCount
            if Counts["cached_input_tokens"] > Counts["input_tokens"]:
                raise ValueError("Invalid live cache counter")
            return Counts
        except (ValueError, KeyError):
            continue
    return None
