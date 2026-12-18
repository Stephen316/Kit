# SPDX-License-Identifier: MIT
"""Run one guarded termination qualification step in the pinned checkout."""
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from HoleTerminationCycle import Run
from HoleTerminationOwner import Prepare

if __name__=="__main__":
    payload=json.load(sys.stdin)
    if not isinstance(payload,dict) or set(payload) not in ({"profile","plan","plan_sha256","training","sources"},{"profile","plan","plan_sha256","training","sources","working_reader","targets"}):
        raise ValueError("invalid termination cycle invocation")
    prepared=Prepare(payload["plan"],payload["plan_sha256"],payload["training"],payload["profile"]["capture_budget"])
    if "targets" in payload:
        from QualifiedHoleTermination import Project
        result=Project(payload["profile"],prepared,payload["sources"],payload["working_reader"],payload["targets"])
    else:
        result=Run(payload["profile"],prepared,payload["sources"])
    print(json.dumps(result,allow_nan=False))
