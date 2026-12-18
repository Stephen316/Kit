# SPDX-License-Identifier: MIT
"""Invoke a depth cycle in its pinned capture checkout."""
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from HoleDepthCycle import Run
from HoleDepthOwner import Prepare

if __name__=="__main__":
    payload=json.load(sys.stdin)
    if not isinstance(payload,dict) or set(payload) not in ({"profile","plan","plan_sha256","sources"},{"profile","plan","plan_sha256","sources","working_reader","targets"}):
        raise ValueError("invalid depth cycle invocation")
    prepared=Prepare(payload["plan"],payload["plan_sha256"],payload["profile"]["capture_budget"])
    if "targets" in payload:
        import HoleDepthOwner as Owner
        from ProgressCapture import Read
        from OperationFields import Require
        from QualifiedHoleDepth import Project
        scope=Owner.Scope(payload["profile"],prepared);Owner.Check(payload["profile"],prepared,scope)
        manifest=Read(scope["output"] / "HoleDepthPrepared.json")
        Require(manifest==dict(prepared=prepared,sources=payload["sources"]),"depth working roster changed")
        result=Project(payload["profile"],prepared,payload["working_reader"],payload["targets"])
    else:
        result=Run(payload["profile"],prepared,payload["sources"])
    print(json.dumps(result,allow_nan=False))
