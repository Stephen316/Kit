# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe
from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import KDefaultParams, ValidateSolid


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def compiled_parts(names=None):
    cases = {}
    for recipe in sorted(KRecipeBuilders):
        name = "written:" + recipe
        if names is None or name in names:
            cases[name] = canonical(CompileRecipe({"recipe": recipe}))
    for recipe in sorted(KDefaultParams):
        name = "paired:" + recipe
        if names is None or name in names:
            cases[name] = canonical(ValidateSolid({"recipe": recipe}))
    return cases


def main():
    parser = argparse.ArgumentParser(description="Capture or compare existing part recipe compilations")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--capture", type=Path)
    group.add_argument("--compare", type=Path)
    parser.add_argument("--demonstrators", type=Path, help="JSON list of case records to compile")
    args = parser.parse_args()
    if args.capture:
        if args.demonstrators:
            parser.error("demonstrators are only compiled during comparison")
        cases = compiled_parts()
        with args.capture.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(canonical({"schema": 1, "cases": cases}) + "\n")
        print(f"captured {len(cases)} existing part recipes")
        return
    baseline = json.loads(args.compare.read_text(encoding="utf-8"))
    if not isinstance(baseline, dict) or set(baseline) != {"schema", "cases"} or baseline["schema"] != 1:
        raise ValueError("invalid baseline snapshot")
    previous = baseline["cases"]
    if not isinstance(previous, dict) or not previous:
        raise ValueError("baseline snapshot has no recipes")
    cases = compiled_parts(set(previous))
    if set(previous) != set(cases):
        raise ValueError("existing recipe roster changed")
    changed = [name for name in cases if cases[name] != previous[name]]
    if changed:
        raise ValueError("compiled bytes differ: " + ", ".join(changed))
    digest = hashlib.sha256(canonical(cases).encode("utf-8")).hexdigest()
    print(f"{len(cases)} existing part recipes byte-identical; aggregate sha256 {digest}")
    if args.demonstrators:
        fixtures = json.loads(args.demonstrators.read_text(encoding="utf-8"))
        if not isinstance(fixtures, list) or len(fixtures) != 2:
            raise ValueError("demonstrators must contain one assembly and one drawing case")
        kinds = set()
        for fixture in fixtures:
            if not isinstance(fixture, dict) or set(fixture) != {"document_kind", "case"}:
                raise ValueError("invalid demonstrator fixture")
            kind = fixture["document_kind"]
            if kind not in ("assembly", "drawing") or kind in kinds:
                raise ValueError("demonstrators must cover assembly and drawing once each")
            compiled = CompileRecipe(fixture["case"])
            compiled_bytes = canonical(compiled).encode("utf-8")
            repeated_bytes = canonical(CompileRecipe(fixture["case"])).encode("utf-8")
            if compiled_bytes != repeated_bytes:
                raise ValueError(f"{kind} demonstrator compilation is not deterministic")
            program = compiled["options"]["program"]
            actual = compiled.get("document_kind", program.get("document_kind", "part"))
            if actual != kind:
                raise ValueError(f"{kind} demonstrator compiled as {actual}")
            kinds.add(kind)
            digest = hashlib.sha256(compiled_bytes).hexdigest()
            print(f"compiled {kind} demonstrator {compiled['recipe']} twice identically; sha256 {digest}")


if __name__ == "__main__":
    main()
