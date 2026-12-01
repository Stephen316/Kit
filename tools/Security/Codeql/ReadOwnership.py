import hashlib as HashTools
import json as JsonTools
from pathlib import Path

from tools.Security.Codeql.DecodeMappings import ReadOwners


# exact rebuilt assets and locked dependency identity bind classification to this candidate
def ReadOwnership(RootPath: Path) -> dict[int, set[str]]:
    VerifyBundle(RootPath)
    MapPath = RootPath / "Documentation/Planning/Generated/BoardSourceMap.json"
    MapData = JsonTools.loads(MapPath.read_text())
    if MapData.get("version") != 3 or MapData.get("sourceRoot"):
        raise ValueError("Unsupported source map")
    LockRoot = RootPath / "re/automation/Planning/Board"
    LockData = JsonTools.loads((LockRoot / "package-lock.json").read_text())["packages"]
    Names: dict[int, set[str]] = {}
    for LineValue, Sources in ReadOwners(MapData).items():
        Packages: set[str] = set()
        for Source in Sources:
            Target = (MapPath.parent / Source).resolve()
            if not Target.is_relative_to(LockRoot / "node_modules"):
                Packages.add("")
                continue
            Relative = Target.relative_to(LockRoot).as_posix().split("/")
            PackageKey = "/".join(
                Relative[:3] if Relative[1].startswith("@") else Relative[:2]
            )
            Entry = LockData.get(PackageKey, {})
            Packages.add(
                f"{PackageKey}@{Entry['version']}" if Entry.get("integrity") else ""
            )
        Names[LineValue] = Packages
    return Names


# every provenance input is mandatory and immutable byte checks reject missing or altered manifests
def VerifyBundle(RootPath: Path) -> None:
    Manifest = JsonTools.loads(
        (RootPath / "Documentation/Planning/BundleManifest.json").read_text()
    )
    Required = {
        "re/automation/Planning/Board/" + FileName
        for FileName in (
            "Build.mjs",
            "Board.jsx",
            "Board.css",
            "package.json",
            "package-lock.json",
        )
    } | {
        "Documentation/Planning/Generated/" + FileName
        for FileName in ("Board.js", "Board.css", "BoardSourceMap.json")
    }
    if set(Manifest) != Required:
        raise ValueError("Incomplete planning bundle provenance")
    for FileName, Digest in Manifest.items():
        if HashTools.sha256((RootPath / FileName).read_bytes()).hexdigest() != Digest:
            raise ValueError("Stale planning bundle provenance")
