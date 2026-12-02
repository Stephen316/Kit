from os import sep as PathSep
from os.path import realpath as RealPath
from pathlib import Path as FilePath
from tempfile import gettempdir as GetTempDir

# disclosed fixtures and private replay controls remain beneath the pinned checkout
KRepoRoot = RealPath(FilePath(__file__).resolve().parents[4])


# test drivers must not turn caller paths into filesystem access outside their fixture roots
def BoundSavedPath(ValuePath: FilePath, Output: bool = False) -> FilePath:
    PathText = RealPath(ValuePath)
    for RootText in (RealPath(GetTempDir()), RealPath("/tmp")):
        if PathText.startswith(RootText + PathSep):
            return FilePath(PathText)
    if not Output and PathText.startswith(KRepoRoot + PathSep):
        return FilePath(PathText)
    raise ValueError("saved part test path is outside the permitted fixture roots")
