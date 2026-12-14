from collections import defaultdict


def routes(groups):
    measured = defaultdict(set)
    for key, group in groups.items():
        rule = group["rule"]
        if rule["reason"] != "native_source_comparison_mismatch" or not rule["field"]:
            continue
        for case, files in group["cases"].items():
            for saved in files:
                measured[(case, saved["file"], saved["sha256"])].add(tuple(rule["field"]))
    result = {}
    for key, group in groups.items():
        reason = group["rule"]["reason"]
        complex_mismatch = reason == "native_source_comparison_mismatch" and any(
            len(measured[(case, saved["file"], saved["sha256"])]) > 1
            for case, files in group["cases"].items() for saved in files
        )
        result[key] = ("gpt-6.2-sol", "medium") if reason == "reader_refusal" or complex_mismatch else ("gpt-6.1-terra", "low")
    return result
