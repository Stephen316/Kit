# SPDX-License-Identifier: MIT
"""Run one hole support qualification cycle in the pinned capture checkout."""
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]

from HoleSupportCycle import Run
from HoleSupportOwner import Prepare


if __name__=="__main__":
    payload=json.load(sys.stdin)
    if not isinstance(payload,dict) or set(payload)!={"profile","plan","plan_sha256"}:
        raise ValueError("invalid hole support cycle invocation")
    prepared=Prepare(payload["plan"],payload["plan_sha256"],payload["profile"]["capture_budget"])
    print(json.dumps(Run(payload["profile"],prepared),allow_nan=False))
