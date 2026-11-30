from ObjectMap import ObjectMap


# publication requires a valid revision bound report before any findings can influence approval
def CheckEnvelope(Report: dict[str, object], Context: dict[str, object]) -> None:
    if set(Report) != {
        "head",
        "base",
        "complete",
        "scope_matches",
        "score",
        "summary",
        "findings",
    }:
        raise ValueError("Unexpected report fields")
    Evidence = ObjectMap(Context["evidence"])
    if Report["head"] != Evidence["head_sha"] or Report["base"] != Evidence["base_sha"]:
        raise ValueError("Report revision mismatch")
    if type(Report["score"]) is not int or not 1 <= Report["score"] <= 5:
        raise ValueError("Score must be an integer between one and five")
    if (
        type(Report["complete"]) is not bool
        or type(Report["scope_matches"]) is not bool
    ):
        raise ValueError("Invalid report verdicts")
    if (
        not isinstance(Report["summary"], str)
        or not 1 <= len(Report["summary"]) <= 6000
    ):
        raise ValueError("Invalid review summary")
