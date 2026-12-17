# SPDX-License-Identifier: MIT
from hashlib import sha256
from pathlib import Path


# scheduled cases need content identities even before a new research revision is committed
def RecipeInputs():
    Root = Path(__file__).resolve().parents[4]
    Sources = {
        Root / "re/automation/FeatureRecipeSpecs.json",
        Root / "re/automation/PairSpecs.json",
        Root / "re/automation/Records.py",
        Root / "re/automation/InferenceGrid/FeatureSpecs.py",
        Root / "re/automation/InferenceGrid/FeatureRoutes.py",
        Root / "re/automation/InferenceGrid/FeatureCatalogue.py",
        Root / "re/automation/CaptureTools/Catalogue/SolidWorks/ValidateSolid.py",
    }
    for Folder in (
        "re/automation/InferenceGrid/RecipeDiscovery",
        "re/automation/InferenceGrid/Authoring",
        "re/automation/CaptureTools/Catalogue/Recipes",
        "re/automation/CaptureTools/Catalogue/Fusion",
    ):
        Sources.update((Root / Folder).glob("*.py"))
    Pins = {}
    for Source in sorted(Sources):
        if (Source.is_symlink() or not Source.is_file()
                or not Source.resolve(strict=True).is_relative_to(Root)
                or any(Parent.is_symlink() for Parent in Source.parents if Parent.is_relative_to(Root))):
            raise ValueError("recipe input is missing or escapes its checkout")
        with Source.open("rb") as Stream:
            Raw = Stream.read(4 * 1024 * 1024 + 1)
        if not Raw or len(Raw) > 4 * 1024 * 1024:
            raise ValueError("recipe input exceeds its byte boundary")
        Pins[Source.relative_to(Root).as_posix()] = {
            "sha256": sha256(Raw).hexdigest(), "size_bytes": len(Raw),
        }
    return Pins
