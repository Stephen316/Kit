# fixed keys prevent event controlled metadata from leaking into public artifacts
def EventCounts() -> dict[str, int]:
    return dict.fromkeys(
        (
            "thread.started",
            "turn.started",
            "turn.completed",
            "turn.failed",
            "item.started",
            "item.updated",
            "item.completed",
            "error",
            "input_tokens",
            "cached_input_tokens",
            "cache_write_input_tokens",
            "output_tokens",
            "reasoning_output_tokens",
            "agent_messages",
            "tool_calls",
            "tool_failures",
            "invalid_lines",
            "unknown_events",
            "oversized_lines",
            "truncated_lines",
        ),
        0,
    )
