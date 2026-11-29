import json as JsonTools

from ObjectMap import ObjectMap
from Runtime.ReadImageApi import ReadImageApi
from Runtime.ReadManifest import ReadManifest


# each trusted image run must identify one bounded receipt rather than arbitrary downloadable artifacts
def ReadRunImage(
    RepoName: str, RunNumber: int, SourceSha: str, Context: dict[str, object]
) -> str | None:
    Artifacts = ObjectMap(
        JsonTools.loads(
            ReadImageApi(
                f"repos/{RepoName}/actions/runs/{RunNumber}/artifacts?per_page=100",
                Context,
            )
        )
    )
    if not isinstance(Artifacts["artifacts"], list):
        raise TypeError("Runtime image artifact inventory is invalid")
    Matches = [
        ObjectMap(Artifact)
        for Artifact in Artifacts["artifacts"]
        if ObjectMap(Artifact).get("name") == "ReviewRuntimeImage"
        and ObjectMap(Artifact).get("expired") is False
    ]
    if len(Matches) != 1:
        return None
    ArtifactId = Matches[0].get("id")
    ArtifactSize = Matches[0].get("size_in_bytes")
    if (
        type(ArtifactId) is not int
        or ArtifactId < 1
        or type(ArtifactSize) is not int
        or not 0 < ArtifactSize <= 65536
    ):
        raise ValueError("Runtime image artifact identity is invalid")
    return ReadManifest(
        ReadImageApi(f"repos/{RepoName}/actions/artifacts/{ArtifactId}/zip", Context),
        SourceSha,
        RepoName,
    )
