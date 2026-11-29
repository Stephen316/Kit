import json as JsonTools
import os as OsTools
import re as RegexTools
import subprocess as ProcessTools
from pathlib import Path

from Runtime.WriteManifest import WriteManifest
from Security.ResolveChannel import ResolveChannel


# maintainers need an immutable runtime digest built solely from the protected default branch
def BuildImage() -> None:
    EventData = JsonTools.loads(
        ResolveChannel(OsTools.environ["GITHUB_EVENT_PATH"]).read_text()
    )
    DefaultRef = "refs/heads/" + EventData["repository"]["default_branch"]
    if OsTools.environ["GITHUB_REF"] != DefaultRef:
        raise ValueError("Runtime images may only be published from the default branch")
    RepoName = OsTools.environ["GITHUB_REPOSITORY"].lower()
    CommitSha = OsTools.environ["GITHUB_SHA"]
    if not RegexTools.fullmatch(r"[0-9a-f]{40}", CommitSha):
        raise ValueError("Invalid runtime source revision")
    PackageName = "ghcr.io/" + RepoName + "-review-runtime"
    ProcessTools.run(
        [
            "docker",
            "login",
            "ghcr.io",
            "--username",
            OsTools.environ["GITHUB_ACTOR"],
            "--password-stdin",
        ],
        input=OsTools.environ["GH_TOKEN"],
        text=True,
        check=True,
        timeout=30,
    )
    MetaPath = Path("ReviewImage.json")
    try:
        ProcessTools.run(
            ["docker", "buildx", "create", "--name", "review-image", "--use"],
            check=True,
            timeout=30,
        )
        ProcessTools.run(
            [
                "docker",
                "buildx",
                "build",
                "--push",
                "--provenance=mode=max",
                "--sbom=true",
                "--metadata-file",
                str(MetaPath),
                "--tag",
                PackageName + ":sha-" + CommitSha,
                "--label",
                "org.opencontainers.image.source=https://github.com/" + RepoName,
                "--label",
                "org.opencontainers.image.revision=" + CommitSha,
                ".github/scripts/Review",
            ],
            check=True,
            timeout=600,
        )
    finally:
        ProcessTools.run(["docker", "logout", "ghcr.io"], check=True, timeout=15)
    ImageDigest = JsonTools.loads(MetaPath.read_text())["containerimage.digest"]
    if not RegexTools.fullmatch(r"sha256:[0-9a-f]{64}", ImageDigest):
        raise ValueError("Image publication did not return an immutable digest")
    WriteManifest(PackageName + "@" + ImageDigest, CommitSha)
    with ResolveChannel(OsTools.environ["GITHUB_STEP_SUMMARY"]).open(
        "a"
    ) as SummaryFile:
        SummaryFile.write(
            "Runtime image built from `"
            + CommitSha
            + "`\n\nRuntime digest `"
            + PackageName
            + "@"
            + ImageDigest
            + "` is available through the verified workflow artifact once the package is public\n"
        )


if __name__ == "__main__":
    BuildImage()
