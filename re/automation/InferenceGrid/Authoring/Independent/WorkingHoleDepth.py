# SPDX-License-Identifier: MIT
"""Attach a prepared depth challenge without dispatching native capture."""
from HoleDepthOwner import Prepare
from OperationFields import Require


def Attach(learning,challenge,profile):
    Require(isinstance(learning,dict),"invalid learning result")
    result=dict(status="held",reason="depth qualification owner is inactive",capture_authorized=False)
    learning["hole_depth_qualification"]=result
    if not isinstance(profile,dict) or profile.get("automatic") is not True or profile.get("capture_budget")==0:
        return result
    try:
        Require(isinstance(challenge,dict) and challenge.get("status")=="prepared" and challenge.get("capture_authorized") is False,"depth challenge unavailable")
        prepared=Prepare(challenge["plan"],challenge["sha256"],profile["capture_budget"])
        result.update(status="prepared",reason="guarded owner must be invoked explicitly",prepared=prepared)
    except (ValueError,TypeError,KeyError) as error:
        result["reason"]=str(error)[:300]
    return result
