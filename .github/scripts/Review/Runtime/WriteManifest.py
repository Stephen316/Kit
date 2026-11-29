import json as JsonTools
from pathlib import Path

from Runtime.ImageHashes import ImageHashes


# later reviews need an authenticated artifact binding the published digest to its exact build inputs
def WriteManifest(ImageName: str, SourceSha: str) -> None:
    Path("ReviewRuntimeImage.json").write_text(
        JsonTools.dumps(
            {"Image": ImageName, "SourceSha": SourceSha, "Sources": ImageHashes()},
            sort_keys=True,
        )
        + "\n"
    )
