# SPDX-License-Identifier: MIT
"""Run the source-bound hole research binder in the pinned checkout."""
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from HoleDepthOwner import Prepare as PrepareDepth
from HoleTerminationOwner import Prepare as PrepareTermination
from HoleResearchModel import Build

if __name__=="__main__":
    value=json.load(sys.stdin)
    if not isinstance(value,dict) or set(value)!={"depth_profile","depth_challenge","termination_profile","termination_challenge","working_reader","targets"}:
        raise ValueError("invalid hole research model invocation")
    depth=value["depth_challenge"];termination=value["termination_challenge"]
    if (depth is None)!=(value["depth_profile"] is None):
        raise ValueError("partial depth qualification scope")
    if depth is not None and depth["sources"]!=termination["sources"]:
        raise ValueError("hole qualification source rosters differ")
    dp=None if depth is None else PrepareDepth(depth["plan"],depth["sha256"],value["depth_profile"]["capture_budget"])
    tp=PrepareTermination(termination["plan"],termination["sha256"],termination["training"],value["termination_profile"]["capture_budget"])
    result=Build(value["depth_profile"],dp,value["termination_profile"],tp,termination["sources"],value["working_reader"],value["targets"])
    print(json.dumps(result,allow_nan=False))
