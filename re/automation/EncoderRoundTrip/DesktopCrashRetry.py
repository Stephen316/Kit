def heap_failure(record, failure, rejected=None):
    code = record.get("exit_code")
    return (
        rejected is None
        and record.get("operation") in {"edit", "reopen", "measure"}
        and record.get("exit_observed") is True
        and record.get("forced_stop") is not True
        and type(record.get("pid")) is int and record["pid"] > 0
        and type(record.get("attached")) in (int, float)
        and type(code) is int and (code & 0xFFFFFFFF) == 0xC0000374
        and failure.get("type") == "AttributeError"
        and failure.get("error") == "<unknown>.Name"
        and failure.get("retryable") is False
    )
