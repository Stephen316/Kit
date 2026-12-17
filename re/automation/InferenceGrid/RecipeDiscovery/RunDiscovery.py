# SPDX-License-Identifier: MIT
from argparse import ArgumentParser
from json import dumps
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[4] / "src")]

from InferenceGrid.FeatureCatalogue import ReadCatalogue
from InferenceGrid.RecipeDiscovery.DiscoverRecipes import DiscoverRecipes
from InferenceGrid.RecipeDiscovery.GenerateRecipes import GenerateRecipes


# a fresh offline process produces consumable cases without starting a vendor or changing controller state
def RunDiscovery():
    Parser = ArgumentParser(allow_abbrev=False)
    Parser.add_argument("--catalogue", type=Path, required=True)
    Parser.add_argument("--catalogue-sha256")
    Parser.add_argument("--mode", choices=("discovery", "qualification", "holdout"), default="discovery")
    Parser.add_argument("--revision")
    Parser.add_argument("--grid", choices=("baseline", "three-values"), default="three-values")
    Parser.add_argument("--seen", action="append", default=[])
    Parser.add_argument("--exclude", action="append", default=[])
    Parser.add_argument("--limit", type=int, default=128)
    Parser.add_argument("--output", type=Path, required=True)
    Parser.add_argument("--draft-cases",action="store_true",help="also compile offline proposals for unwritten scopes")
    Args = Parser.parse_args()
    try:
        Catalogue = ReadCatalogue(Args.catalogue, Args.catalogue_sha256)
        if Args.revision is None:
            if Args.seen or Args.exclude or Args.grid != "three-values" or Args.limit != 128:
                raise ValueError("generation controls require --revision")
            Report = DiscoverRecipes(Catalogue, Args.mode)
        else:
            Report = GenerateRecipes(Catalogue, Args.revision, Args.mode, Args.grid,
                                     Args.seen, Args.exclude, Args.limit)
        if Args.draft_cases:
            if Args.revision is not None:
                raise ValueError("offline drafts cannot be mixed with authoring cases")
            from InferenceGrid.RecipeDiscovery.DraftCases import CompileDrafts
            Report["draft_cases"]=CompileDrafts(Report)
        Raw = dumps(Report, sort_keys=True, indent=2, allow_nan=False) + "\n"
        Args.output.parent.mkdir(parents=True, exist_ok=True)
        with Args.output.open("x", encoding="utf-8", newline="\n") as Stream:
            Stream.write(Raw)
    except (OSError, ValueError, KeyError, TypeError) as Error:
        Parser.exit(1, f"recipe discovery refused: {Error}\n")
    print(dumps({"output": str(Args.output), "mode": Args.mode,
                 "counts": Report.get("counts", Report.get("inventory", {}).get("counts")),
                 "samples": len(Report.get("samples", {})),
                 "native_acceptance": "not_established"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(RunDiscovery())
