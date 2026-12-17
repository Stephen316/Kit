# SPDX-License-Identifier: MIT
"""Resume only the frozen cut pair outside the working reader process."""
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from ConditionalCutCycle import Run

if __name__=="__main__":
    profile,proposal,path,build=json.load(sys.stdin)
    for step in range(3):
        receipt=Run(profile,proposal,Path(path),build=build,dispatch=profile["capture_budget"]>0)
        if receipt["status"]!="progress":
            break
    print(json.dumps(receipt,allow_nan=False))
