import json as JsonTools
import sys as SysTools
from pathlib import Path


# recorded github responses exercise the actual publisher transport without account credentials
def ServeRecorded() -> None:
    Fixture = JsonTools.loads(Path("Fixture.json").read_text())
    Route = SysTools.argv[2]
    Payload = JsonTools.load(SysTools.stdin) if "--input" in SysTools.argv else None
    with Path("Requests.jsonl").open("a") as OutputFile:
        _ = OutputFile.write(
            JsonTools.dumps({"route": Route, "payload": Payload}) + "\n"
        )
    if Route.endswith("/pulls/123"):
        print(JsonTools.dumps(Fixture["pull"]))
        return
    if Route.endswith("/git/ref/heads/main"):
        print(JsonTools.dumps({"object": {"sha": "b" * 40}}))
        return
    if "/files?" in Route:
        print(
            JsonTools.dumps(
                [
                    {
                        "filename": "Source.py",
                        "status": "modified",
                        "patch": "@@ -1,3 +1,3 @@\n before\n-old\n+new\n after",
                    }
                ]
            )
        )
        return
    if "/reviews?" in Route or "/comments?" in Route:
        print("[]")
        return
    if Route.endswith("/reviews") and Payload is not None:
        print(
            JsonTools.dumps(
                {
                    "user": {"id": Fixture["reviewer"]["UserId"]},
                    "commit_id": Payload["commit_id"],
                    "state": {
                        "APPROVE": "APPROVED",
                        "COMMENT": "COMMENTED",
                        "REQUEST_CHANGES": "CHANGES_REQUESTED",
                    }[Payload["event"]],
                }
            )
        )
        return
    if Route.endswith("/check-runs") and Payload is not None:
        print(JsonTools.dumps({"app": {"id": Fixture["reviewer"]["AppId"]}}))
        return
    if "/check-runs?" in Route:
        print(
            JsonTools.dumps(
                {
                    "check_runs": [
                        {
                            "id": 1,
                            "status": (
                                "in_progress"
                                if Fixture["ci"] == "pending"
                                else "completed"
                            ),
                            "conclusion": (
                                None if Fixture["ci"] == "pending" else "failure"
                            ),
                        }
                    ]
                }
            )
        )
        return
    raise ValueError("Unexpected recorded API route: " + Route)


if __name__ == "__main__":
    ServeRecorded()
