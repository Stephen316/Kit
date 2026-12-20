# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from json import dumps, loads
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.SolidBatchSize import KSolidBatchCases
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from Records import digest

KExtensions = {"part": ".SLDPRT", "assembly": ".SLDASM", "drawing": ".SLDDRW"}


def IsBaseline(Name, Recipe, Kind):
    return isinstance(Recipe, str) and bool(Recipe) and Name in {
        f"{Recipe}-solidworks-baseline-{letter}{KExtensions[Kind]}" for letter in ("a", "b")
    }


def CheckPrerequisiteSource(Source, Content, Recipe, CaseId, Kind):
    if not IsBaseline(Source.name, Recipe, Kind):
        raise ValueError(f"recipe input refused: prerequisite {Recipe}/{CaseId} requires a baseline save")
    ConfigPath = Source.parent.parent / "ConfiguredCase.json"
    InputPath = Source.parent.parent / "InputCase.json"
    ReceiptPath = Source.parent / "receipt.json"
    try:
        ConfigBytes = ConfigPath.read_bytes()
        Config = loads(ConfigBytes)
        Input = loads(InputPath.read_bytes()) if InputPath.exists() else Config
        Receipt = loads(ReceiptPath.read_bytes())
        Fields = ("recipe", "case", "role", "kind")
        InputDeps = [{Key: Row.get(Key) for Key in Fields} for Row in Input.get("prerequisites", [])]
        ConfigDeps = [{Key: Row.get(Key) for Key in Fields} for Row in Config.get("prerequisites", [])]
        Files = Receipt["native_files"]
        Matches = [Row for Row in Files if Row.get("file") == Source.name]
        if (Source.parent.name != Recipe or Config["recipe"] != Recipe
            or Config.get("document_kind", "part") != Kind
            or Input.keys() != Config.keys()
            or any(Input[Key] != Config[Key] for Key in Input if Key != "prerequisites")
            or InputDeps != ConfigDeps or digest(Input)[:16] != CaseId
            or Receipt["recipe_id"] != Recipe or Receipt["errors"] != 0
            or Receipt["configuration_sha256"] != sha256(ConfigBytes).hexdigest()
            or len(Matches) != 1 or Matches[0]["size_bytes"] != len(Content)
            or Matches[0]["sha256"] != sha256(Content).hexdigest()
            or Matches[0]["save_errors"] != 0 or Matches[0]["save_warnings"] != 0):
            raise ValueError("source receipt or case identity mismatch")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as Error:
        raise ValueError(f"recipe input refused: prerequisite {Recipe}/{CaseId} source receipt or case identity mismatch") from Error


def PreparePrerequisites(Cases, OutputPath, Sources):
    Sources = {} if Sources is None else Sources
    if not isinstance(Sources, dict):
        raise ValueError("recipe input refused: prerequisite sources must be a mapping")
    Identities = {(Case["recipe"], digest(Case)[:16]): Index for Index, Case in enumerate(Cases)}
    Edges = [set() for _ in Cases]
    Copies, Prepared = {}, []
    for Index, Case in enumerate(Cases):
        Dependencies = Case.get("prerequisites", [])
        if not isinstance(Dependencies, list):
            raise ValueError("recipe input refused: prerequisites must be a list")
        Resolved = []
        for Dependency in Dependencies:
            if not isinstance(Dependency, dict) or not {"recipe", "case", "role", "kind"} <= Dependency.keys() or Dependency.keys() - {"recipe", "case", "role", "kind", "file", "sha256"}:
                raise ValueError("recipe input refused: invalid prerequisite entry")
            Recipe, CaseId = Dependency["recipe"], Dependency["case"]
            Kind, Role = Dependency["kind"], Dependency["role"]
            if (not isinstance(Recipe, str) or not Recipe or not isinstance(CaseId, str) or not CaseId
                or Kind not in ("part", "assembly") or Role not in ("component", "model")):
                raise ValueError("recipe input refused: invalid prerequisite identity, role or kind")
            Identity = (Recipe, CaseId)
            if Identity in Identities:
                Parent = Identities[Identity]
                if Cases[Parent].get("document_kind", "part") != Kind:
                    raise ValueError(f"recipe input refused: prerequisite {Recipe}/{CaseId} kind mismatch")
                Edges[Index].add(Parent)
            Source = Sources.get(Identity, Dependency.get("file"))
            Scheduled = isinstance(Source, dict)
            if Scheduled:
                if set(Source) != {"path", "sha256"}:
                    raise ValueError("invalid scheduled prerequisite")
                ExpectedPin = Source["sha256"]
                Source = Source["path"]
            if not isinstance(Source, (str, Path)) or not Path(Source).is_absolute():
                raise ValueError(f"recipe input refused: prerequisite {Recipe}/{CaseId} requires an existing absolute source file")
            Source = Path(Source)
            if Source.is_symlink() or not Source.is_file() or Source.suffix != KExtensions[Kind]:
                raise ValueError(f"recipe input refused: prerequisite {Recipe}/{CaseId} missing or wrong {KExtensions[Kind]} extension")
            Content = Source.read_bytes()
            Pin = sha256(Content).hexdigest()
            if (Scheduled and ExpectedPin != Pin) or ("sha256" in Dependency and Dependency["sha256"] != Pin):
                raise ValueError(f"recipe input refused: prerequisite {Recipe}/{CaseId} sha256 mismatch")
            CheckPrerequisiteSource(Source, Content, Recipe, CaseId, Kind)
            Relative = Path("Prerequisites") / Pin / Source.name
            Copies[str(Relative)] = Content
            Resolved.append({**Dependency, "file": Relative.as_posix(), "sha256": Pin})
        Prepared.append({**Case, "prerequisites": Resolved} if "prerequisites" in Case else Case)
    Order, Remaining = [], set(range(len(Cases)))
    while Remaining:
        Ready = [Index for Index in sorted(Remaining) if not (Edges[Index] & Remaining)]
        if not Ready:
            raise ValueError("recipe input refused: cyclic prerequisite cases")
        Order.extend(Ready)
        Remaining.difference_update(Ready)
    for Relative in Copies:
        if len(str(OutputPath / Relative).encode("utf-16-le")) // 2 >= 260:
            raise ValueError("recipe input refused: prerequisite path exceeds the SOLIDWORKS application limit")
    return Prepared, Order, Copies


# native filenames must fit application limits before a licensed process is started
def CheckBatchPaths(CaseValue, CaseOutput):
    Recipe = CaseValue["recipe"]
    Suffixes = ["baseline-a", "baseline-b"]
    if "program" in CaseValue["options"]:
        Program = CaseValue["options"]["program"]
        Suffixes.extend(
            "edit-" + Edit["parameter"] + "-" + (
                "changed" if CaseValue.get("document_kind", "part") != "part"
                else format(Edit["value"], ".17g")
            )
            for Edit in Program["edits"]
        )
        Suffixes.extend(Variant["name"] for Variant in Program["variants"])
        if Program.get("operation", {}).get("kind") == "reference_curve":
            WitnessPath = CaseOutput / Recipe / "curve-witnesses" / ("0" * 16 + ".SLDPRT")
            if len(str(WitnessPath).encode("utf-16-le")) // 2 >= 260:
                raise ValueError("SOLIDWORKS curve witness path exceeds the application limit")
    else:
        Suffixes.extend(
            "edit-" + Parameter + "-" + "0" * 32
            for Parameter in CaseValue["parameters"]
        )
        Suffixes.extend(
            ("units-inch", "plane-yz", "direction-negative", "termination-through-all")
        )
    for Suffix in Suffixes:
        NativePath = (
            CaseOutput / Recipe / (Recipe + "-solidworks-" + Suffix + KExtensions[CaseValue.get("document_kind", "part")])
        )
        if len(str(NativePath).encode("utf-16-le")) // 2 >= 260:
            raise ValueError(
                "SOLIDWORKS native archive path exceeds the application limit"
            )


# real disk preparation can be verified without launching the native application boundary
def PrepareBatch(Cases, OutputDirectory, *, PrerequisiteFiles=None):
    if not isinstance(Cases, list) or not 1 <= len(Cases) <= KSolidBatchCases:
        raise ValueError(
            f"SOLIDWORKS native batch requires one to {KSolidBatchCases} configured cases"
        )
    Normal = [ValidateSolid(CaseValue) for CaseValue in Cases]
    OutputPath = Path(OutputDirectory).resolve()
    SourceRoot = Path(__file__).resolve().parents[5]
    if OutputPath.is_relative_to(SourceRoot) or OutputPath.exists():
        raise ValueError(
            "SOLIDWORKS native batch requires a fresh directory outside the checkout"
        )
    Inputs = Normal
    Normal, Order, Copies = PreparePrerequisites(Normal, OutputPath, PrerequisiteFiles)
    Configurations = [
        dumps(CaseValue, sort_keys=True, allow_nan=False) + "\n" for CaseValue in Normal
    ]
    Pins = [sha256(Content.encode()).hexdigest() for Content in Configurations]
    if len(Pins) != len(set(Pins)):
        raise ValueError("SOLIDWORKS native batch cannot repeat a configured case")
    CasePaths = [OutputPath / ("Case" + CasePin[:16]) for CasePin in Pins]
    if len(CasePaths) != len(set(CasePaths)):
        raise ValueError("SOLIDWORKS native batch case directory prefixes collide")
    for CaseValue, CaseOutput in zip(Normal, CasePaths, strict=True):
        CheckBatchPaths(CaseValue, CaseOutput)
    OutputPath.mkdir(parents=True)
    for Relative, Content in Copies.items():
        Target = OutputPath / Relative
        Target.parent.mkdir(parents=True, exist_ok=True)
        with Target.open("xb") as CopyFile:
            CopyFile.write(Content)
    Manifest = {"schema": 1, "cases": []}
    for Index in Order:
        Content, CaseOutput = Configurations[Index], CasePaths[Index]
        CaseOutput.mkdir()
        CasePath = CaseOutput / "ConfiguredCase.json"
        with CasePath.open("x", encoding="utf-8", newline="\n") as ConfigFile:
            ConfigFile.write(Content)
        if Normal[Index].get("prerequisites"):
            with (CaseOutput / "InputCase.json").open("x", encoding="utf-8", newline="\n") as InputFile:
                InputFile.write(dumps(Inputs[Index], sort_keys=True, allow_nan=False) + "\n")
        Manifest["cases"].append(
            {"configuration": str(CasePath), "output": str(CaseOutput)}
        )
    ManifestPath = OutputPath / "BatchManifest.json"
    with ManifestPath.open("x", encoding="utf-8", newline="\n") as ManifestFile:
        ManifestFile.write(dumps(Manifest, sort_keys=True, allow_nan=False) + "\n")
    return {
        "cases": Normal,
        "outputs": CasePaths,
        "manifest": ManifestPath,
        "manifest_sha256": sha256(ManifestPath.read_bytes()).hexdigest(),
        "configuration_sha256": Pins,
    }
