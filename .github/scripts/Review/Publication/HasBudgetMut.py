from Runtime.ReadDeadline import ReadDeadline


# expired approval budgets must preserve findings without retaining permission to approve
def HasBudgetMut(Context: dict[str, object]) -> bool:
    try:
        ReadDeadline(Context)
    except TimeoutError:
        Context["approval_gate"] = {
            "passed": False,
            "reason": "Review deadline expired; findings retained without approval",
        }
        return False
    return True
