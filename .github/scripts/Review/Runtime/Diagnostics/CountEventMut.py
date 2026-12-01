import json as JsonTools


# unknown names and arbitrary strings must never become diagnostic keys or values
def CountEventMut(Payload: bytes, Counts: dict[str, int]) -> None:
    try:
        Event = JsonTools.loads(Payload)
    except (ValueError, RecursionError):
        Counts["invalid_lines"] += 1
        return
    if not isinstance(Event, dict):
        Counts["invalid_lines"] += 1
        return
    EventType = Event.get("type")
    if EventType not in (
        "thread.started",
        "turn.started",
        "turn.completed",
        "turn.failed",
        "item.started",
        "item.updated",
        "item.completed",
        "error",
    ):
        Counts["unknown_events"] += 1
        return
    Counts[EventType] += 1
    if EventType == "turn.completed" and isinstance(Event.get("usage"), dict):
        for Field in (
            "input_tokens",
            "cached_input_tokens",
            "cache_write_input_tokens",
            "output_tokens",
            "reasoning_output_tokens",
        ):
            Value = Event["usage"].get(Field)
            if type(Value) is int and 0 <= Value <= 10**12:
                Counts[Field] += Value
    ItemData = Event.get("item")
    if EventType != "item.completed" or not isinstance(ItemData, dict):
        return
    if ItemData.get("type") == "agent_message":
        Counts["agent_messages"] += 1
    if ItemData.get("type") == "mcp_tool_call":
        Counts["tool_calls"] += 1
        if ItemData.get("status") == "failed":
            Counts["tool_failures"] += 1
