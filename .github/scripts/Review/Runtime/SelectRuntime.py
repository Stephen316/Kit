import json as JsonTools
import os as OsTools
from pathlib import Path

from CheckPull import CheckPull
from HasMention import HasMention
from ObjectMap import ObjectMap
from Runtime.ReadDeadline import ReadDeadline
from Security.ResolveChannel import ResolveChannel


# queued duplicate mention requests must not rotate account credentials after their native receipt exists
def SelectRuntime() -> None:
    Context = ObjectMap(JsonTools.loads(Path("ReviewInput/Context.json").read_text()))
    Evidence = ObjectMap(Context["evidence"])
    RepoName = OsTools.environ["GITHUB_REPOSITORY"]
    PullData = CheckPull(RepoName, Evidence)
    CommentId = Context.get("mention_comment")
    if PullData["state"] != "open" or type(CommentId) is not int or CommentId < 1:
        raise ValueError("Account runtime requires an admitted mention")
    Config = ObjectMap(
        JsonTools.loads(
            Path(".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
        )
    )
    Settings = ObjectMap(Config["AccountReview"])
    ShouldRun = not HasMention(RepoName, str(Evidence["head_sha"]), CommentId, Settings)
    if ShouldRun:
        ReadDeadline(Context, 40)
    with ResolveChannel(OsTools.environ["GITHUB_OUTPUT"]).open("a") as OutputFile:
        OutputFile.write(f"run={'true' if ShouldRun else 'false'}\n")


if __name__ == "__main__":
    SelectRuntime()
