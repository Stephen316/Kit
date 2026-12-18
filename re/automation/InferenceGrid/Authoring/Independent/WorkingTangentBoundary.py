# SPDX-License-Identifier: MIT
"""Prepare the bounded sharp-exit tangent counterexample for the existing owner."""

from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from NativeAcceptance.Records import ReadBytes
from TangentChainBoundary import SCHEMA
from TangentFixtureDispatch import Record, Require, ValidateRequest, WriteNew
from WorkingTangentFixture import Attach as Fixture


REQUEST = "TangentBoundaryRequest.json"
COMPARISON = "TangentBoundaryComparison.json"


def Prepare(run):
    request = dict(schema=SCHEMA, role="native-switch-challenge", width_mm=40, height_mm=25,
                   depth_mm=12, corner_radius_mm=6, fillet_radius_mm=1.25, exit_angle_deg=21)
    raw = Record(request)
    ValidateRequest(raw)
    path = run / REQUEST
    try:
        WriteNew(path, raw)
    except FileExistsError:
        Require(ReadBytes(path, 1024) == raw, "working tangent boundary request changed")
    return path, sha256(raw).hexdigest()


def Attach(learning, tangent_challenge, run, *, dispatch=False):
    """Use the shared fixture allowance for the sharp-exit counterexample."""
    return Fixture(learning, tangent_challenge, run, dispatch=dispatch, prepare=Prepare,
                   comparison_artifact=COMPARISON)
