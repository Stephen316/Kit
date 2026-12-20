# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from json import loads
from math import isclose
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaptureTools.Catalogue.SolidWorks.PrepareBatch import IsBaseline, KExtensions
from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders


def VerifyPrerequisites(CaseValue, BatchPath):
    for Entry in CaseValue.get("prerequisites", []):
        if not isinstance(Entry, dict):
            raise ValueError("recipe input refused: invalid pinned prerequisite")
        FileName = Entry.get("file")
        Kind = Entry.get("kind")
        if not isinstance(FileName, str) or Kind not in ("part", "assembly"):
            raise ValueError("recipe input refused: invalid pinned prerequisite")
        Relative = Path(FileName)
        if Relative.is_absolute() or ".." in Relative.parts or "\\" in FileName or not IsBaseline(Relative.name, Entry.get("recipe"), Kind):
            raise ValueError("recipe input refused: prerequisite path or extension is invalid")
        PathValue = BatchPath / Relative
        try:
            Resolved = PathValue.resolve(strict=True)
            if (not Resolved.is_relative_to(BatchPath) or PathValue.is_symlink()
                or not Resolved.is_file() or sha256(Resolved.read_bytes()).hexdigest() != Entry.get("sha256")):
                raise ValueError("recipe input refused: prerequisite file or sha256 mismatch")
        except OSError as Error:
            raise ValueError(f"recipe input refused: prerequisite file is unavailable: {FileName}") from Error


# native measurements need immutable archive and independent process witnesses before admission
def VerifySolid(CaseValue, OutputDirectory, *, Routine=False):
    CaseValue = ValidateSolid(CaseValue)
    OutputPath = Path(OutputDirectory).resolve(strict=True)
    VerifyPrerequisites(CaseValue, OutputPath.parent)
    RecipeKey = CaseValue["recipe"]
    RecipePath = OutputPath / RecipeKey
    CasePin = sha256((OutputPath / "ConfiguredCase.json").read_bytes()).hexdigest()
    Receipt = loads((RecipePath / "receipt.json").read_bytes())
    Measurements = (RecipePath / "measurements.json").read_bytes()
    Report = loads(Measurements)
    DocumentKind = CaseValue.get("document_kind", "part")
    if DocumentKind != "part":
        if (Routine or Report.get("document_kind") != DocumentKind
            or Report.get("recipe_id") != RecipeKey
            or loads((OutputPath / "ConfiguredCase.json").read_bytes()) != CaseValue):
            raise ValueError("SOLIDWORKS document capture requires a matching fresh-process configuration")
    if "program" in CaseValue["options"] and (
        (DocumentKind == "part" and Report["written_recipe_sha256"]
         != CaseValue["options"]["program"]["recipe_sha256"])
        or Report["specifications_sha256"]
        != sha256(
            (
                Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
            ).read_bytes()
        ).hexdigest()
    ):
        raise ValueError(
            "SOLIDWORKS written recipe source differs from its native receipt"
        )
    if (
        Receipt["recipe_id"] != RecipeKey
        or Receipt["errors"] != 0
        or Report["errors"] != []
        or Receipt["measurement_receipt_sha256"] != sha256(Measurements).hexdigest()
        or Receipt["configuration_sha256"] != CasePin
        or Report["configuration_sha256"] != CasePin
        or Report["configured_case"] != CaseValue
    ):
        raise ValueError("SOLIDWORKS authoring receipt or configured source mismatch")
    if Routine:
        from CaptureTools.Catalogue.SolidWorks.VerifyRoutine import VerifyRoutine

        VerifyRoutine(OutputPath, Report, CasePin)
    elif Report.get("verification_mode", "fresh_process") != "fresh_process":
        raise ValueError("fresh-process acceptance cannot consume routine evidence")
    Owners = [] if Routine else [
        loads((OutputPath / (PhaseName + "-owner.json")).read_bytes())
        for PhaseName in ("first", "second")
    ]
    Lifetimes = [] if Routine else [
        loads((OutputPath / (PhaseName + "-native.json")).read_bytes())
        for PhaseName in ("first", "second")
    ]
    Desktop = not Routine and any(Owner.get("exit_method") == "owned_force_stop" for Owner in Owners)
    if Desktop and DocumentKind != "part":
        raise ValueError("document prerequisites require ordered fresh processes")
    if Desktop:
        from CaptureTools.Catalogue.SolidWorks.VerifyDesktopCatalogue import VerifyDesktopCatalogue
        VerifyDesktopCatalogue(OutputPath, Report, Owners, Lifetimes)
    elif not Routine and (
        any(Owner["owned_process_exit_observed"] is not True for Owner in Owners)
        or Owners[0]["pid"] == Owners[1]["pid"]
        or Owners[0]["created"] >= Owners[1]["created"]
        or Report["authoring_process_id"] != Owners[0]["pid"]
        or Report["reopen_process_id"] != Owners[1]["pid"]
        or any(
            Native["pid"] != Owner["pid"]
            or Native["initial_documents"] != 0
            or Native["background_control"] is not True
            or Native["normal_exit_requested"] is not True
            or Native["cleanup_errors"] != []
            or "failure" in Native
            for Native, Owner in zip(Lifetimes, Owners, strict=True)
        )
    ):
        raise ValueError("SOLIDWORKS authoring lacks independent owned process exits")
    Observed = Report["observations"]
    if Routine:
        Observed = {**Observed, "fresh_reopen": Observed["document_reopen"]}
    Before = Observed["healthy_control_before"]
    After = Observed["healthy_control_after"]
    if (
        Before["native_sha256"] != After["native_sha256"]
        or Before["body_count"] != After["body_count"]
        or Before["body_count"] <= 0
        or not isclose(
            Before["volume_mm3"], After["volume_mm3"], rel_tol=1e-9, abs_tol=1e-6
        )
        or any(
            not isclose(First, Second, rel_tol=1e-9, abs_tol=1e-6)
            for First, Second in zip(
                Before["center_of_mass_mm"], After["center_of_mass_mm"], strict=True
            )
        )
    ):
        raise ValueError("SOLIDWORKS before and after controls disagree")
    Archives = []
    # a checker meeting a reading it does not expect rejects that case instead of stopping the whole batch
    try:
        ExpectedFiles = CheckSolidReads(CaseValue, Observed)
    except (KeyError, IndexError, TypeError, AttributeError, StopIteration) as Error:
        raise ValueError(f"native reading shape differs: {type(Error).__name__} {Error}") from Error
    NativeFiles = Receipt["native_files"]
    Names = [NativeFile["file"] for NativeFile in NativeFiles]
    if (
        len(Names) != len(set(Names))
        or set(Names) != ExpectedFiles
        or Report["saves"] != NativeFiles
    ):
        raise ValueError(
            "SOLIDWORKS receipt differs from the complete native reopen roster"
        )
    for NativeFile in NativeFiles:
        FileName = NativeFile["file"]
        if Path(FileName).name != FileName or not FileName.startswith(
            RecipeKey + "-solidworks-"
        ) or Path(FileName).suffix != KExtensions.get(CaseValue.get("document_kind", "part")):
            raise ValueError("SOLIDWORKS receipt archive name is outside the recipe")
        NativePath = RecipePath / FileName
        if (
            NativePath.is_symlink()
            or NativePath.resolve(strict=True).parent != RecipePath
        ):
            raise ValueError("SOLIDWORKS receipt archive escapes the recipe directory")
        Content = NativePath.read_bytes()
        if (
            len(Content) != NativeFile["size_bytes"]
            or sha256(Content).hexdigest() != NativeFile["sha256"]
            or NativeFile["save_errors"] != 0
            or NativeFile["save_warnings"] != 0
        ):
            raise ValueError(
                "SOLIDWORKS native archive differs from its accepted receipt"
            )
        Archives.append({**NativeFile, "path": str(NativePath)})
    Accepted = {
        "verification_mode": "document_reopen" if Routine else "fresh_process",
        "application": "solidworks",
        "case": CaseValue,
        "configuration_sha256": CasePin,
        "measurements": Report,
        "receipt": Receipt,
        "archives": Archives,
        "native_owners": Owners,
        "native_lifetimes": Lifetimes,
    }
    if CaseValue["options"].get("program", {}).get("operation", {}).get("kind") == "reference_curve":
        from CaptureTools.Catalogue.SolidWorks.CheckReferenceCurve import VerifyCurveSnapshots
        Accepted["curve_geometry_witnesses"] = VerifyCurveSnapshots(Observed, RecipePath)
    if DocumentKind != "part":
        Accepted["recipe_scope"] = {
            "document_kind": DocumentKind, "demonstrator_only": True,
            "all_written_variations_verified": False,
        }
    elif "program" in CaseValue["options"]:
        Descriptor = KRecipeBuilders[RecipeKey]
        Accepted["recipe_scope"] = {
            "supported_variants": list(Descriptor["supported_variants"]),
            "unsupported_variants": list(Descriptor["unsupported_variants"]),
            "all_written_variations_verified": not Descriptor["unsupported_variants"],
        }
    return Accepted
