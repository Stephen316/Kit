import json as JsonTools
import re as RegexTools
from io import BytesIO
from zipfile import ZipFile

from Runtime.ImageHashes import ImageHashes


# authenticated workflow artifacts may select an image only when its immutable inputs still match
def ReadManifest(Content: bytes, SourceSha: str, RepoName: str) -> str | None:
    if len(Content) > 65536:
        raise ValueError("Runtime image manifest archive exceeds limit")
    with ZipFile(BytesIO(Content)) as Archive:
        if Archive.namelist() != ["ReviewRuntimeImage.json"]:
            raise ValueError("Runtime image artifact has unexpected entries")
        EntryInfo = Archive.getinfo("ReviewRuntimeImage.json")
        if EntryInfo.file_size > 4096 or EntryInfo.flag_bits & 1:
            raise ValueError("Runtime image manifest exceeds bounds")
        Manifest = JsonTools.loads(Archive.read(EntryInfo))
    if not isinstance(Manifest, dict) or set(Manifest) != {
        "Image",
        "SourceSha",
        "Sources",
    }:
        raise ValueError("Runtime image manifest schema is invalid")
    if Manifest["SourceSha"] != SourceSha:
        raise ValueError("Runtime image source differs from its workflow")
    if Manifest["Sources"] != ImageHashes():
        return None
    ImageName = Manifest["Image"]
    Expected = "ghcr.io/" + RepoName.lower() + "-review-runtime"
    if not isinstance(ImageName, str) or not RegexTools.fullmatch(
        RegexTools.escape(Expected) + r"@sha256:[0-9a-f]{64}", ImageName
    ):
        raise ValueError("Runtime image digest is invalid")
    return ImageName
