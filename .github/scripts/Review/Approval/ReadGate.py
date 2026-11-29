# draft and conflict state qualify code approval while ci remains an independent merge gate
def ReadGate(PullData: dict[str, object]) -> dict[str, object]:
    if PullData["draft"]:
        return {"passed": False, "reason": "PR is a draft"}
    if PullData.get("mergeable") is not True:
        return {
            "passed": False,
            "reason": "PR has conflicts or mergeability is pending",
        }
    return {
        "passed": True,
        "reason": "Code approval; CI is enforced separately at merge",
    }
