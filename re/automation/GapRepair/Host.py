import os
from pathlib import Path

from CatalogueReplay import METADATA_LIMIT, sha256
from GapRepair.Run import validate_profile
from InferenceInputs import parse_metadata, read_file
from InferenceGrid.BuilderDevelopment.Generation.GenerationPaths import CheckComponents


def standing_profile():
    override = os.environ.get("KIT_SOLIDWORKS_REPAIR_PROFILE")
    path = Path(override) if override is not None else Path.home() / ".kit/desktop/SolidWorksRepair.json"
    if not path.is_absolute():
        raise ValueError("the standing SOLIDWORKS repair profile must have an absolute path")
    try:
        raw = read_file(CheckComponents(path), 64 * 1024)
    except FileNotFoundError:
        if override is not None:
            raise
        return None, None
    profile = parse_metadata(raw)
    saved = profile.pop("saved_catalogue", None)
    return validate_profile(profile), saved


def pin_saved_catalogue(value):
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise ValueError("saved_catalogue must identify an absolute CatalogueResult.json")
    path = CheckComponents(Path(value))
    if path.name != "CatalogueResult.json" or not CheckComponents(path.parent / "Store").is_dir():
        raise ValueError("saved_catalogue requires CatalogueResult.json and its adjacent Store")
    return {"path": str(path), "sha256": sha256(read_file(path, METADATA_LIMIT))}
