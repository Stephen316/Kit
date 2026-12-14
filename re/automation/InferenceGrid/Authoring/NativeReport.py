import json

from InferenceInputs import unique_object, validate_metadata


def ParseNativeReport(content):
    if len(content) > 16 * 1024 * 1024:
        raise ValueError("native report exceeds its byte limit")
    try:
        report = json.loads(content, object_pairs_hook=unique_object)
        if not isinstance(report, dict):
            raise ValueError("native report must be an object")
        if "cases" not in report:
            validate_metadata(report)
            return report
        cases = report["cases"]
        if not isinstance(cases, list) or not cases:
            raise ValueError("native report requires a nonempty case array")
        validate_metadata({**report, "cases": [None] * len(cases)})
        for case in cases:
            validate_metadata(case, depth=2)
        return report
    except RecursionError as error:
        raise ValueError("inference metadata exceeds its structural limit") from error
