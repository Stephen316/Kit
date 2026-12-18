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
    if not isinstance(payload,dict) or set(payload) not in ({"profile","plan","plan_sha256"},
                                                             {"profile","plan","plan_sha256","working_reader","targets"},
                                                             {"profile","plan","plan_sha256","face_identity"}):
        raise ValueError("invalid hole support cycle invocation")
    prepared=Prepare(payload["plan"],payload["plan_sha256"],payload["profile"]["capture_budget"])
    if "face_identity" in payload:
        if payload["face_identity"] is not True:raise ValueError("invalid face identity request")
        from HoleTypedFaceComparison import Collect
        result=Collect(payload["profile"],prepared)
    elif "targets" in payload:
        from QualifiedHoleSupport import Project
        result=Project(payload["profile"],prepared,payload["working_reader"],payload["targets"])
    else:
        result=Run(payload["profile"],prepared)
    print(json.dumps(result,allow_nan=False))
