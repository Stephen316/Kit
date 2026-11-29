from typing import cast as CastValue


# live permission and app receipts must change independently from the originally admitted request
def CreateRoutes(CaseName: str, Settings: dict[str, object]) -> dict[str, object]:
    Comment: dict[str, object] = {
        "id": 27,
        "body": CastValue(list[str], Settings["MentionCommands"])[0],
        "created_at": "2026-11-29T10:00:00Z",
        "updated_at": (
            "2026-11-29T10:01:00Z" if CaseName == "edited" else "2026-11-29T10:00:00Z"
        ),
        "user": {"id": 1, "login": "review-user", "type": "User"},
        "issue_url": "https://api.github.com/repos/TryUniCAD/Kit/issues/415",
    }
    Routes: dict[str, object] = {
        "repos/TryUniCAD/Kit/issues/415": {"state": "open", "pull_request": {}},
        "repos/TryUniCAD/Kit/collaborators/review-user/permission": {
            "permission": "read" if CaseName == "unauthorized" else "write"
        },
        "repos/TryUniCAD/Kit/pulls/415": {
            "state": "open",
            "head": {"sha": "a" * 40, "repo": {"full_name": "TryUniCAD/Kit"}},
            "base": {"ref": "main", "repo": {"full_name": "TryUniCAD/Kit", "id": 1}},
        },
        "repos/TryUniCAD/Kit/git/ref/heads/main": {"object": {"sha": "b" * 40}},
        "repos/TryUniCAD/Kit/commits/"
        + "a" * 40
        + "/check-runs": {
            "check_runs": (
                [
                    {
                        "app": {"id": Settings["AppId"]},
                        "name": Settings["CheckName"],
                        "output": {
                            "summary": "Receipt\n\nMention comment: 27\n\nSnapshot"
                        },
                    }
                ]
                if CaseName == "handled"
                else []
            )
        },
    }
    if CaseName != "deleted":
        Routes["repos/TryUniCAD/Kit/issues/comments/27"] = Comment
    return Routes
