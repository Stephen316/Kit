# SPDX-License-Identifier: MIT
"""Validate only requests already pinned by a blind-depth qualification plan."""
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads
from math import isclose
from HoleDepthChallenge import Replay
from OperationFields import Require


def ValidateRequest(request,plan,pin):
    rows=Replay(plan,pin)["cases"]
    Require(isinstance(request,dict) and set(request)=={"case","feature","snapshot","discriminator"},"invalid depth request")
    Require(request["feature"]=="family:holes:simple-hole" and request["snapshot"]==plan["snapshot"],"depth request scope differs")
    matches=[row for row in rows if request["discriminator"]=="hole-depth:"+pin+":"+row["role"]]
    Require(len(matches)==1 and request["case"]==matches[0]["case"] and ValidateSolid(request["case"])==request["case"],"depth request differs from frozen role")
    return request["case"],request["feature"]


def ValidateMeasurements(report,row):
    observations=report["measurements"]["observations"]
    CheckSolidReads(row["case"],observations)
    edits=observations["edits"]
    Require(len(edits)==1 and edits[0]["parameter"]=="diameter_mm","depth edit roster differs")
    prefix="hole-depth-qualification-solidworks-"
    files={prefix+"baseline-a.SLDPRT":row["expectation"][0],prefix+"baseline-b.SLDPRT":row["expectation"][0],
           edits[0]["saved_file"]:row["expectation"][1]}
    Require(len(files)==3 and set(files)==set(observations["reopened_files"]),"depth reopened roster differs")
    for name,expected in files.items():
        measured=observations["reopened_files"][name]
        Require(measured["body_count"]==expected["body_count"] and isclose(measured["volume_mm3"],expected["volume_mm3"],rel_tol=1e-9,abs_tol=1e-6)
            and len(measured["center_of_mass_mm"])==3 and all(isclose(a,b,rel_tol=1e-9,abs_tol=1e-6)
            for a,b in zip(measured["center_of_mass_mm"],expected["center_of_mass_mm"],strict=True)),"depth independent mass expectation differs")
        features=[f for f in measured["feature_tree"] if f.get("name")=="RecipeFeature" and f.get("type")=="SketchHole"]
        Require(len(features)==1 and features[0]["operation"]["type"]==0
            and isclose(features[0]["operation"]["depth_m"]*1000,expected["depth_mm"],rel_tol=1e-9,abs_tol=1e-6),"native blind depth differs")
