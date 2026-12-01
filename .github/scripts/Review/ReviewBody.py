from ObjectMap import ObjectMap
from Publication.FormatEvidence import FormatEvidence
from Publication.FormatFindings import FormatFindings
from Publication.SafeText import SafeText


# every reported issue remains visible even when it cannot be attached to a changed diff line
def ReviewBody(
    Report: dict[str, object], Context: dict[str, object], Verdict: str
) -> str:
    VerdictText = {
        "APPROVE": "Approved",
        "COMMENT": "Reviewed; not approved",
        "REQUEST_CHANGES": "Changes requested",
    }[Verdict]
    Coverage = (
        "complete" if Report["complete"] and Context["input_complete"] else "incomplete"
    )
    if "review_scope" in Context:
        Coverage = "scoped diff assessment"
    Sections = [
        f"## {VerdictText}",
        f"**Soundness: {Report['score']}/5** · Coverage: **{Coverage}**",
        SafeText(Report["summary"]),
        *(
            [
                "This is a budget-sized diff review, not exhaustive whole-file or repository verification. "
                + f"Selected files: {ObjectMap(Context['review_scope'])['selected_files']} of {ObjectMap(Context['review_scope'])['changed_files']}. "
                + f"Complete planning inputs: {ObjectMap(Context['review_scope'])['planning_input_files']}. "
                + "Excerpts may be partial; unselected source is outside this review."
            ]
            if "review_scope" in Context
            else []
        ),
        FormatFindings(Report, Context),
        FormatEvidence(Report, Context),
    ]
    if Context.get("mention_comment") is not None:
        Sections.append(f"Mention comment: {Context['mention_comment']}")
    Sections.append(f"Review snapshot: {ObjectMap(Context['evidence'])['review_id']}")
    Content = "\n\n".join(Sections)
    if len(Content) > 60000:
        raise ValueError("Review exceeds GitHub publication limit")
    return Content
