import json as JsonTools
import os as OsTools
import re as RegexTools
import subprocess as ProcessTools
from pathlib import Path

from ObjectMap import ObjectMap
from Runtime.FindImage import FindImage
from Runtime.ReadDeadline import ReadDeadline


# pinned public images remove repeated installation while initial rollout retains the existing trusted build
def SelectImage() -> None:
    Context = ObjectMap(JsonTools.loads(Path("ReviewInput/Context.json").read_text()))
    Settings = ObjectMap(
        ObjectMap(
            JsonTools.loads(
                Path(".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
            )
        )["AccountReview"]
    )
    ImageName = Settings.get("RuntimeImage")
    if ImageName is None:
        try:
            ImageName = FindImage(Context)
        except (
            ValueError,
            TypeError,
            TimeoutError,
            ProcessTools.CalledProcessError,
            ProcessTools.TimeoutExpired,
        ):
            ImageName = None
    if ImageName is None:
        ProcessTools.run(
            [
                "docker",
                "build",
                "--tag",
                "kit-review-runtime",
                ".github/scripts/Review",
            ],
            check=True,
            timeout=min(120, ReadDeadline(Context, 40)),
        )
        return
    Expected = (
        "ghcr.io/" + OsTools.environ["GITHUB_REPOSITORY"].lower() + "-review-runtime"
    )
    if not isinstance(ImageName, str) or not RegexTools.fullmatch(
        RegexTools.escape(Expected) + r"@sha256:[0-9a-f]{64}", ImageName
    ):
        raise ValueError(
            "Runtime image must name the repository package by immutable digest"
        )
    try:
        ProcessTools.run(
            ["docker", "pull", ImageName],
            check=True,
            timeout=min(90, ReadDeadline(Context, 40)),
        )
    except ProcessTools.CalledProcessError:
        if Settings.get("RuntimeImage") is not None:
            raise
        ProcessTools.run(
            [
                "docker",
                "build",
                "--tag",
                "kit-review-runtime",
                ".github/scripts/Review",
            ],
            check=True,
            timeout=min(120, ReadDeadline(Context, 40)),
        )
        return
    ProcessTools.run(
        ["docker", "tag", ImageName, "kit-review-runtime"],
        check=True,
        timeout=min(10, ReadDeadline(Context, 40)),
    )


if __name__ == "__main__":
    SelectImage()
