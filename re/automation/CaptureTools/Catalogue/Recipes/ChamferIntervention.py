# SPDX-License-Identifier: MIT
"""Emit one capture-only distance-distance chamfer intervention as JSON."""
import argparse
import json
from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe

PAIRS = ((3, 2), (4, 2), (3, 1))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair",choices=("3,2","4,2","3,1"))
    args=parser.parse_args()
    pair=tuple(map(int,args.pair.split(",")))
    if pair not in PAIRS:
        raise ValueError("unsupported intervention pair")
    names={(3,2):"chamfer-distance-distance",(4,2):"chamfer-distance-study-first",(3,1):"chamfer-distance-study-second"}
    case=CompileRecipe({"recipe":names[pair]})
    json.dump(case,__import__("sys").stdout,indent=2,sort_keys=True,allow_nan=False)
    print()


if __name__=="__main__":
    main()
