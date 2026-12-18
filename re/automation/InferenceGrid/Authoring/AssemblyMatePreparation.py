# SPDX-License-Identifier: MIT
"""Prepare two separately pinned, stopped mate qualification plans."""
from hashlib import sha256
from pathlib import Path

from InferenceGrid.Authoring.AssemblyController import MateRole, MateFamily, Stage
from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
from InferenceGrid.Authoring.ProgressCapture import Worktree, Write, Read
from InferenceGrid.Authoring.RunAuthorBatch import RunAuthorBatch
from InferenceGrid.FeatureCatalogue import ReadCatalogue
from Records import digest


def Catalogue(root):
    return ReadCatalogue(root/"re/solidworks/PlannerCatalog/Sources/FeaturePlan.json",None)


def Prepare(root,revision,directory,family="parallel"):
    if family not in ("parallel","coincident","perpendicular"):
        raise ValueError("unsupported mate fixture family")
    root=Path(root).absolute(); directory=Path(directory).absolute()
    if root.resolve(strict=True)!=root or directory.resolve()!=directory or directory.is_relative_to(root):
        raise ValueError("mate preparation requires an external nonredirected directory")
    Worktree(root,revision)
    directory.mkdir(mode=0o700)
    catalogue=Catalogue(root)
    roles={}
    for role in ("training","validation"):
        folder=directory/role
        folder.mkdir(mode=0o700)
        request=folder/"Request.json"
        Write(request,dict(schema_version=2,document_demonstrators=["assembly-"+family+"-face-"+role]))
        result=RunAuthorBatch(folder/"Prepared",root,revision,{"solidworks":catalogue},1200,None,
                              CasePath=request,Workers=1,PrepareOnly=True)
        if result["status"]!="prepared":
            raise ValueError("mate authoring preparation failed")
        plan_path=folder/"Prepared"/"AuthoringPlan.json"
        plan=Read(plan_path)
        if MateRole(plan)!=role or MateFamily(plan)!=family or plan!=BuildAuthorPlan({"solidworks":catalogue},revision,request):
            raise ValueError("mate plan differs from its role request")
        roles[role]=dict(request=str(request),request_sha256=sha256(request.read_bytes()).hexdigest(),
                         plan=str(plan_path),plan_file_sha256=sha256(plan_path.read_bytes()).hexdigest(),
                         plan_sha256=digest(plan),samples=len(plan["samples"]))
    if roles["training"]["plan_sha256"]==roles["validation"]["plan_sha256"]:
        raise ValueError("mate qualification plans are not distinct")
    Worktree(root,revision)
    return dict(status="prepared",source_root=str(root),source_revision=revision,family=family,roles=roles,
                capture_authorized=False,native_acceptance="not_established")


def VerifyPrepared(prepared):
    if prepared.get("status")!="prepared" or prepared.get("capture_authorized") is not False:
        raise ValueError("invalid mate preparation or role")
    family=prepared.get("family","parallel")
    if family not in ("parallel","coincident","perpendicular"):
        raise ValueError("unsupported mate fixture family")
    root=Path(prepared["source_root"]).absolute(); revision=prepared["source_revision"]
    Worktree(root,revision)
    catalogue=Catalogue(root)
    plans={}
    for name in ("training","validation"):
        entry=prepared["roles"][name]
        request=Path(entry["request"]).absolute(); path=Path(entry["plan"]).absolute()
        request_value=Read(request,entry["request_sha256"])
        if request_value!=dict(schema_version=2,document_demonstrators=["assembly-"+family+"-face-"+name]):
            raise ValueError("mate role request changed")
        plan=Read(path,entry["plan_file_sha256"])
        if (digest(plan)!=entry["plan_sha256"] or MateRole(plan)!=name or MateFamily(plan)!=family or
                plan!=BuildAuthorPlan({"solidworks":catalogue},revision,request)):
            raise ValueError("mate role plan changed")
        plans[name]=(request,plan)
    if prepared["roles"]["training"]["plan_sha256"]==prepared["roles"]["validation"]["plan_sha256"]:
        raise ValueError("mate role plans overlap")
    return root,revision,catalogue,plans


def StagePrepared(prepared,role,profile):
    if role not in ("training","validation"):
        raise ValueError("invalid mate role")
    root,revision,catalogue,plans=VerifyPrepared(prepared)
    request,plan=plans[role]
    result=Stage(root,plan,request,catalogue,profile)
    if result["qualification_role"]!=role or result["qualification_family"]!=prepared.get("family","parallel") or result["plan_sha256"]!=digest(plan) or result["capture_authorized"] is not False:
        raise ValueError("staged mate controller differs from prepared role")
    Worktree(root,revision)
    return result
