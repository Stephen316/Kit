from ObjectMap import ObjectMap
from Publication.SafeText import SafeText


# collapsible evidence keeps revision and approval limitations available without obscuring the review verdict
def FormatEvidence(Report: dict[str, object], Context: dict[str, object]) -> str:
    Runtime = ObjectMap(Context["review_runtime"])
    GateInfo = ObjectMap(Context["approval_gate"])
    EvidenceRows = [
        (
            "Coverage",
            (
                "Complete"
                if Report["complete"] and Context["input_complete"]
                else "Incomplete; approval blocked"
            ),
        ),
        (
            "Scope",
            (
                "Matches claimed delivery"
                if Report["scope_matches"]
                else "Needs attention"
            ),
        ),
        ("Approval gate", GateInfo["reason"]),
        ("Reviewed head", Report["head"]),
        ("Reviewed base", Report["base"]),
        ("Model", f"{Runtime['model']} / {Runtime['reasoning_effort']} reasoning"),
        ("Service tier", Runtime.get("service_tier", "Not recorded")),
        ("Trusted policy", Context["policy_sha"]),
    ]
    if GateInfo.get("run_id") is not None:
        EvidenceRows.append(("Approval CI run", GateInfo["run_id"]))
    if Context.get("generated_verification") is not None:
        EvidenceRows.append(
            ("Generated sources", "Exact trusted reconstruction verified")
        )
    if "review_scope" in Context:
        Scope = ObjectMap(Context["review_scope"])
        EvidenceRows.append(("Review mode", "Budget sized diff assessment"))
        EvidenceRows.append(
            ("Selected files", f"{Scope['selected_files']} of {Scope['changed_files']}")
        )
        EvidenceRows.append(("Outside scope files", Scope["outside_scope_files"]))
        EvidenceRows.append(
            (
                "Approval scope",
                "Assessed changed-code excerpts only; no native acceptance or reconstruction certification",
            )
        )
        EvidenceRows[0] = (
            "Coverage",
            "Declared excerpts only; no exhaustive coverage claimed",
        )
    Content = [
        "<details>",
        "<summary>Verification and approval checks</summary>",
        "",
        "| Check | Result |",
        "| --- | --- |",
    ]
    Content.extend(
        f"| {Label} | {SafeText(Value).replace('|', '&#124;')} |"
        for Label, Value in EvidenceRows
    )
    return "\n".join([*Content, "", "</details>"])
