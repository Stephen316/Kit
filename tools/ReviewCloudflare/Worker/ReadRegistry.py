from __future__ import annotations

from json import loads
from typing import TYPE_CHECKING, cast

from ReadObject import ReadObject

if TYPE_CHECKING:
    from WorkerTypes import ReviewRegistry, ReviewSettings


# deploy configuration must preserve one validated source for privileged review commands
def ReadRegistry(Settings: ReviewSettings) -> ReviewRegistry:
    Registry = ReadObject(loads(Settings.REVIEW_REGISTRY))
    Account = ReadObject(Registry["AccountReview"])
    AppIdentity = Account["AppId"]
    Commands = Account["MentionCommands"]
    Workflow = Account["Workflow"]
    if type(AppIdentity) is not int or AppIdentity <= 0:
        raise ValueError("Invalid application identity")
    if not isinstance(Commands, list) or not Commands:
        raise ValueError("Invalid mention commands")
    CommandItems = cast(list[object], Commands)
    if not all(
        isinstance(Command, str) and 0 < len(Command) <= 128 for Command in CommandItems
    ):
        raise ValueError("Invalid mention commands")
    if not isinstance(Workflow, str) or not Workflow.startswith(".github/workflows/"):
        raise ValueError("Invalid review workflow")
    return {
        "AccountReview": {
            "AppId": AppIdentity,
            "MentionCommands": [str(Command) for Command in CommandItems],
            "Workflow": Workflow,
        }
    }
