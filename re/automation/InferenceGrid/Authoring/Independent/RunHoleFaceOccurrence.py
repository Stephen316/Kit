# SPDX-License-Identifier: MIT
"""Run one bounded face occurrence calibration step in a pinned checkout."""
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from HoleFaceOccurrenceOwner import Run

if __name__=="__main__":
    value=json.load(sys.stdin)
    if not isinstance(value,dict) or set(value)!={"profile","plan","plan_sha256"}:
        raise ValueError("invalid face calibration invocation")
    print(json.dumps(Run(value["profile"],value["plan"],value["plan_sha256"]),allow_nan=False))
