import json as JsonTools
from pathlib import Path
from typing import BinaryIO, cast

from ObjectMap import ObjectMap
from Runtime.ReadUsageMut import ReadUsageMut
from Runtime.PriceUsage import PriceUsage


# safe usage survives retries failures and timeouts without publishing raw model events
def RecordUsage(
    EventsFile: BinaryIO,
    Elapsed: float,
    Outcome: str,
    TraceUsage: dict[str, int] | None = None,
) -> None:
    UsagePath = Path("ReviewUsage/Usage.json")
    UsagePath.parent.mkdir(mode=0o700, exist_ok=True)
    Summary: dict[str, object] = (
        ObjectMap(JsonTools.loads(UsagePath.read_text())) if UsagePath.exists() else {}
    )
    Attempts = cast(list[object], Summary.get("attempts", []))
    try:
        UsageRows = ReadUsageMut(EventsFile)
    except (ValueError, KeyError):
        UsageRows = []
    Attempts.append(
        {
            "outcome": Outcome,
            "elapsed_seconds": round(Elapsed, 3),
            "usage_complete": Outcome == "success" and bool(UsageRows),
            "turns": UsageRows,
        }
    )
    Summary["attempts"] = Attempts
    Summary["status"] = Outcome
    Summary["reported_input_tokens"] = sum(
        int(str(ObjectMap(TurnData)["input_tokens"]))
        for Attempt in Attempts
        for TurnData in cast(list[object], ObjectMap(Attempt)["turns"])
    )
    Summary["reported_output_tokens"] = sum(
        int(str(ObjectMap(TurnData)["output_tokens"]))
        for Attempt in Attempts
        for TurnData in cast(list[object], ObjectMap(Attempt)["turns"])
    )
    Summary["reported_cached_input_tokens"] = sum(
        int(str(ObjectMap(TurnData)["cached_input_tokens"]))
        for Attempt in Attempts
        for TurnData in cast(list[object], ObjectMap(Attempt)["turns"])
    )
    Summary["usage_complete"] = all(
        ObjectMap(Attempt)["usage_complete"] is True for Attempt in Attempts
    )
    if TraceUsage is not None:
        Summary["reported_input_tokens"] = TraceUsage["input_tokens"]
        Summary["reported_cached_input_tokens"] = TraceUsage["cached_input_tokens"]
        Summary["reported_output_tokens"] = TraceUsage["output_tokens"]
    Summary["usage_source"] = (
        "session_token_count" if TraceUsage is not None else "cli_turn_completed"
    )
    Summary["base_api_equivalent_nano_usd"] = PriceUsage(
        int(str(Summary["reported_input_tokens"])),
        int(str(Summary["reported_cached_input_tokens"])),
        int(str(Summary["reported_output_tokens"])),
    )
    Summary["base_api_equivalent_usd"] = (
        f"{int(str(Summary['base_api_equivalent_nano_usd'])) / 1000000000:.9f}"
    )
    UsagePath.write_text(JsonTools.dumps(Summary, indent=2) + "\n")
    UsagePath.chmod(0o600)
