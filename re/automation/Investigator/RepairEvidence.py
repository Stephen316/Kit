def consented(value, share):
    if isinstance(value, dict):
        return {key: consented(item, share) for key, item in value.items() if share or key != "failures"}
    if isinstance(value, list):
        return [consented(item, share) for item in value]
    return value


def affirmative(action, result):
    tool = action["tool"]
    if tool == "replay_rejection":
        return (result.get("status") == "guard_observed" and result.get("validated") is True
                and result.get("unchanged_decoder_outcome") is True
                and type(result.get("native_verified_cases")) is int and result["native_verified_cases"] > 0
                and result.get("withheld_cases", 0) >= 1 and result.get("diagnostic_count", 0) > 0
                and bool(result.get("failures", {}).get("observations"))
                and bool(result.get("semantic_evidence_sha256")) and bool(result.get("evidence_id")))
    if tool == "read_source":
        return bool(result.get("sha256") and result.get("text") and result.get("path"))
    if tool == "search_source":
        return bool(result.get("matches"))
    if tool == "failure_groups":
        return bool(result.get("gaps")) and all(gap.get("cases", 0) > 0 for gap in result["gaps"])
    if tool == "stream_inventory":
        return result.get("total_native_controls", 0) >= 3 and result.get("withheld_cases", 0) >= 1 and bool(result.get("streams"))
    if tool == "correlate":
        return bool(result.get("evidence_id")) and result.get("withheld_cases", 0) >= 1 and result.get("status") in {"refuted", "ambiguous", "unresolved", "hypothesis"}
    if tool in {"loader_follow", "loader_field_summary"}:
        return result.get("status") in {"authenticated_retained_receipt", "authenticated_retained_facts_projection"} and bool(result.get("rows"))
    if tool == "loader_query":
        return result.get("status") == "static_query_observed" and result.get("match_count", 0) > 0 and bool(result.get("evidence_id"))
    if tool in {"wait_capture", "capture_status"}:
        return (result.get("status") == "native_evidence_available" and
                type(result.get("native_verified_cases")) is int and result["native_verified_cases"] > 0
                and result.get("native_stage") in {"complete", "partial"} and bool(result.get("capture_receipt")))
    return False
