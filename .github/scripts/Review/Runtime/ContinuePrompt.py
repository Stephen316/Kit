import json as JsonTools


# continuation must preserve earlier findings while directing the same session toward unfinished assessment
def ContinuePrompt(Missing: list[object]) -> str:
    if not Missing:
        return (
            "Continue the same review retaining all prior findings. Required source receipts are complete but your assessment was incomplete. "
            "Seek specific missing caller context using the source tools and reassess the original revision. "
            "Retain an incomplete verdict if material context remains unavailable."
        )
    return (
        "Continue the same review retaining all prior findings. The trusted receipt identifies the next unread byte ranges: "
        + JsonTools.dumps(Missing[:128], separators=(",", ":"))
        + ". Read these using review_source and complete the assessment against the original context. "
        "Retain an incomplete verdict if material context remains unavailable."
    )
