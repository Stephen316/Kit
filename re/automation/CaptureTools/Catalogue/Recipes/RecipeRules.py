# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isfinite
from pathlib import PurePosixPath, PureWindowsPath
import re

from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders, KDocumentBuilders


# compilation never interprets prose or accepts controls absent from the reviewed executable descriptor
def RecipeRules(CaseValue):
    if isinstance(CaseValue, dict) and CaseValue.get("recipe") in KDocumentBuilders:
        return DocumentRules(CaseValue)
    if isinstance(CaseValue, dict) and CaseValue.get("document_kind", "part") == "part":
        CaseValue = {Key: Value for Key, Value in CaseValue.items() if Key != "document_kind"}
    if not isinstance(CaseValue, dict) or set(CaseValue) - {
        "recipe",
        "parameters",
        "options",
    }:
        raise ValueError("recipe case requires recipe parameters and options only")
    RecipeKey = CaseValue.get("recipe")
    if not isinstance(RecipeKey, str) or RecipeKey not in KRecipeBuilders:
        raise ValueError("recipe has no reviewed reusable executable builder")
    Descriptor = KRecipeBuilders[RecipeKey]
    Overrides = CaseValue.get("parameters", {})
    Options = CaseValue.get("options", {})
    if (
        not isinstance(Overrides, dict)
        or set(Overrides) - Descriptor["defaults"].keys()
    ):
        raise ValueError("unknown reusable recipe driving parameter")
    if not isinstance(Options, dict) or set(Options) - {
        "basis",
        "direction",
        "variant",
        "program",
        "seed_height_mm",
        "hole_depth_mm",
    }:
        raise ValueError("unknown reusable recipe option")
    if "seed_height_mm" in Options:
        Height = Options["seed_height_mm"]
        if RecipeKey != "hole-support-qualification" or type(Height) not in (int, float) or not isfinite(Height) or not 6 <= Height <= 50:
            raise ValueError("seed height qualification requires a finite hole seed height from 6 to 50 mm")
    if RecipeKey == "hole-support-qualification" and "seed_height_mm" not in Options:
        raise ValueError("hole support qualification requires an explicit seed height")
    if "hole_depth_mm" in Options:
        Depth = Options["hole_depth_mm"]
        if RecipeKey != "hole-depth-qualification" or type(Depth) not in (int, float) or not isfinite(Depth) or not 2 <= Depth <= 8:
            raise ValueError("hole depth qualification requires a finite blind depth from 2 to 8 mm")
    if RecipeKey == "hole-depth-qualification" and "hole_depth_mm" not in Options:
        raise ValueError("hole depth qualification requires an explicit blind depth")
    Parameters = {**Descriptor["defaults"], **Overrides}
    for ParamName, ParamValue in Parameters.items():
        Lower, Upper = Descriptor["domains"][ParamName]
        if (
            type(ParamValue) not in (int, float)
            or not isfinite(ParamValue)
            or not Lower <= ParamValue <= Upper
        ):
            raise ValueError(
                f"recipe parameter {ParamName} is outside its finite numeric domain"
            )
        Parameters[ParamName] = float(ParamValue)
    if RecipeKey in ("pattern-linear", "pattern-circular") and Parameters["count"] not in ((2,3) if RecipeKey=="pattern-linear" else (3,4)):
        raise ValueError("pattern count must be an admitted integer")
    Basis = Options.get("basis", "XZ" if Descriptor["operation"] == "revolve" else "XY")
    Direction = Options.get("direction", 1)
    Variant = Options.get("variant", "baseline")
    if RecipeKey == "hole-depth-qualification" and Variant != "baseline":
        raise ValueError("hole depth qualification only supports blind baseline")
    if not isinstance(Basis, str) or Basis not in Descriptor["basis"]:
        raise ValueError("reusable recipe does not support the selected basis")
    if type(Direction) is not int or Direction not in Descriptor["direction"]:
        raise ValueError("reusable recipe does not support the selected direction")
    if (
        not isinstance(Variant, str)
        or Variant not in ("baseline", "units-inch", "midplane-wall", "tangent-chain-off", "through-all")
        or (Descriptor["operation"] == "feature_insert" and Variant != "baseline")
        or (Variant == "midplane-wall" and RecipeKey != "extrude-thin")
        or (Variant == "tangent-chain-off" and RecipeKey != "fillet-constant")
        or (Variant == "through-all" and RecipeKey not in ("hole-simple", "hole-support-qualification"))
    ):
        raise ValueError("reusable recipe does not implement the selected variant")
    if "minor_mm" in Parameters and Parameters["minor_mm"] >= Parameters["major_mm"]:
        raise ValueError("ellipse minor radius must be below major radius")
    if (
        "inner_radius_mm" in Parameters
        and Parameters["inner_radius_mm"] >= Parameters["outer_radius_mm"]
    ):
        raise ValueError("revolution radii must remain strictly ordered")
    if (
        "angle1_deg" in Parameters
        and Parameters["angle1_deg"] + Parameters["angle2_deg"] > 360
    ):
        raise ValueError(
            "two direction revolution angles must sum to at most 360 degrees"
        )
    NormalOptions = {"basis": Basis, "direction": Direction, "variant": Variant}
    if "seed_height_mm" in Options:
        NormalOptions["seed_height_mm"] = float(Options["seed_height_mm"])
    if "hole_depth_mm" in Options:
        NormalOptions["hole_depth_mm"] = float(Options["hole_depth_mm"])
    return {
        "recipe": RecipeKey,
        "parameters": Parameters,
        "options": NormalOptions,
    }, Descriptor


def TypedValue(Name, Specification, Value):
    Kind = Specification["type"]
    if isinstance(Value, dict) and set(Value) == {"type", "value"}:
        if Value["type"] != Kind:
            raise ValueError(f"parameter {Name} has the wrong type")
        Value = Value["value"]
    if Kind in ("real", "integer"):
        if type(Value) not in ((int, float) if Kind == "real" else (int,)) or not isfinite(Value):
            raise ValueError(f"parameter {Name} requires a finite {Kind}")
        Lower, Upper = Specification["domain"]
        if not Lower <= Value <= Upper:
            raise ValueError(f"parameter {Name} is outside its domain")
        return float(Value) if Kind == "real" else Value
    if Kind == "boolean":
        Valid = type(Value) is bool
    elif Kind == "enum":
        Valid = isinstance(Value, str) and Value in Specification["choices"]
    elif Kind == "text":
        Valid = isinstance(Value, str) and bool(Value.strip()) and len(Value) <= 128 and Value.isprintable()
    elif Kind == "document":
        Valid = isinstance(Value, dict) and set(Value) == {"recipe", "case", "role", "kind"}
        if Valid:
            Valid = all(isinstance(Value[Key], str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", Value[Key]) for Key in ("recipe", "case"))
            Valid = Valid and Value["role"] == Specification["role"] and Value["kind"] == Specification["kind"]
    else:
        raise ValueError(f"parameter {Name} has an unsupported type")
    if not Valid:
        raise ValueError(f"parameter {Name} has an invalid {Kind} value")
    return {"type": Kind, "value": Value}


def DocumentRules(CaseValue):
    if set(CaseValue) - {"recipe", "document_kind", "parameters", "options", "prerequisites"}:
        raise ValueError("unknown document recipe fields")
    Descriptor = KDocumentBuilders[CaseValue["recipe"]]
    Kind = Descriptor["document_kind"]
    if CaseValue.get("document_kind", Kind) != Kind:
        raise ValueError("document kind does not match recipe")
    Overrides = CaseValue.get("parameters", {})
    Specs = Descriptor["parameters"]
    if not isinstance(Overrides, dict) or set(Overrides) - Specs.keys():
        raise ValueError("unknown document recipe parameter")
    Options = CaseValue.get("options", {})
    if not isinstance(Options, dict) or set(Options) - {"program"}:
        raise ValueError("unknown document recipe option")
    Parameters = {Name: TypedValue(Name, Spec, Overrides.get(Name, Spec["default"])) for Name, Spec in Specs.items()}
    if CaseValue["recipe"] in ("assembly-parallel-face-qualification", "assembly-coincident-face-qualification", "assembly-concentric-face-qualification", "assembly-perpendicular-face-qualification") and any(Parameters[Name]["value"] != Specs[Name]["default"] for Name in ("first_component", "second_component")):
        raise ValueError("assembly face fixture requires its pinned component cases")
    Prerequisites = []
    for Name, Spec in Specs.items():
        if Spec["type"] == "document" and Parameters[Name]["value"] not in Prerequisites:
            Prerequisites.append(Parameters[Name]["value"].copy())
    for Name, Spec in Specs.items():
        if Spec["type"] == "document" and "edit" in Spec:
            Edited = TypedValue(Name, Spec, Spec["edit"])
            if Edited != Parameters[Name] and Edited["value"] not in Prerequisites:
                Prerequisites.append(Edited["value"].copy())
    Supplied = CaseValue.get("prerequisites", Prerequisites)
    if not isinstance(Supplied, list) or len(Supplied) != len(Prerequisites):
        raise ValueError("document prerequisites do not match parameters")
    for Expected, Actual in zip(Prerequisites, Supplied):
        if not isinstance(Actual, dict) or set(Actual) not in (set(Expected), set(Expected) | {"file", "sha256"}) or any(Actual.get(Key) != Value for Key, Value in Expected.items()):
            raise ValueError("document prerequisites do not match parameters")
        if "file" in Actual:
            File = Actual["file"]
            Digest = Actual["sha256"]
            if (not isinstance(File, str) or not File or not isinstance(Digest, str)
                or not re.fullmatch(r"[0-9a-f]{64}", Digest)
                or File in (".", "..")
                or PurePosixPath(File).is_absolute() or PureWindowsPath(File).is_absolute()
                or PureWindowsPath(File).drive or ".." in PurePosixPath(File).parts
                or ".." in PureWindowsPath(File).parts):
                raise ValueError("invalid resolved document prerequisite")
    return {"recipe": CaseValue["recipe"], "document_kind": Kind, "parameters": Parameters, "prerequisites": Supplied, "options": {}}, Descriptor
