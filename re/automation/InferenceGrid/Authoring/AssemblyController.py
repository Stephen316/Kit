# SPDX-License-Identifier: MIT
"""Stage reciprocal assembly controls on the existing single-resource controller."""
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from contextlib import closing

from InferenceGrid.Authoring.RunAuthorBatch import RunAuthorBatch,ReadAuthorRun
from InferenceGrid.CatalogueRuntime import HoldCatalogue
from Records import digest,read_record


def MateFamily(plan):
    recipes=sorted(row["case"]["recipe"] for row in plan["samples"].values())
    for family in ("parallel", "coincident", "perpendicular"):
        if recipes==["P03", "assembly-"+family+"-face-qualification", "extrude-midplane"]:
            return family
    return None


def MateRole(plan):
    rows=[row["case"] for row in plan["samples"].values()]
    recipes=sorted(row["recipe"] for row in rows)
    family=MateFamily(plan)
    if family:
        case=next(row for row in rows if row["recipe"]=="assembly-"+family+"-face-qualification")
        offset=case["parameters"]["offset_mm"]
        if type(offset) not in (int,float) or offset not in (50,70):
            raise ValueError("unsupported mate qualification control")
        return "training" if offset==50 else "validation"
    if recipes==["P03", "assembly-component-state", "assembly-component-state", "extrude-midplane"]:
        return None
    raise ValueError("unapproved assembly stage roster")


def Inspect(folder,root,expected,host):
    with HoldCatalogue(folder):
        plan,run=ReadAuthorRun(folder,root,"solidworks")
        if plan!=expected or run.get("assembly_stage") is not True:
            raise ValueError("assembly authoring plan changed")
        settings=read_record(folder/"SolidWorksHost.json")
        if any(settings.get(k)!=v for k,v in host.items()) or settings["verification_mode"]!="fresh_process":
            raise ValueError("staged assembly host changed")
        role=MateRole(plan)
        submissions=read_record(folder/"AuthoringSubmissions.json")["submissions"]
        captures={job for row in submissions for job in row["capture"]}
        decodes={row["decode"] for row in submissions}
        samples=[identity for row in submissions for identity in row["samples"]]
        if sorted(samples)!=sorted(plan["samples"]) or len(captures)!=(2 if role else 3) or len(decodes)!=(3 if role else 4):
            raise ValueError("assembly controller roster differs")
        ledger=folder/"Store/ledger.sqlite3"
        if ledger.resolve(strict=True)!=ledger:
            raise ValueError("assembly controller redirected")
        with closing(sqlite3.connect(ledger.as_uri()+"?mode=ro",uri=True)) as db:
            db.execute("BEGIN")
            jobs=db.execute("SELECT id,definition,state FROM jobs").fetchall()
            resource=db.execute("SELECT available,capacity FROM resources WHERE name=?",(run["resources"]["solidworks"],)).fetchone()
            attempts=db.execute("SELECT count(*) FROM attempts").fetchone()[0]
        if {k for k,_,_ in jobs}!=captures|decodes or not resource or resource[1]!=1:
            raise ValueError("assembly job or resource roster differs")
        definitions={k:json.loads(d) for k,d,_ in jobs}
        hashes={name:sha256((folder/name).read_bytes()).hexdigest() for name in (
            "AuthoringPlan.json","AuthoringRun.json","Supervisor.json","Registry.json","SolidWorksHost.json","AuthoringSubmissions.json")}
        ordered=[definitions[k] for k,_,_ in jobs]
        owner_pin=sha256(json.dumps(ordered,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        parents={row["capture"][0] for row in submissions
                 if plan["samples"][row["samples"][0]]["case"].get("document_kind","part")=="part"}
        if len(parents)!=1:
            raise ValueError("assembly prerequisite batch changed")
        for row in submissions:
            capture,=row["capture"]
            identity,=row["samples"]
            expected_doc=plan["samples"][identity]["case"].get("document_kind")=="assembly"
            job=definitions[capture]
            if (job["kind"]!="capture.catalogue.solidworks.batch" or job["max_attempts"]!=1
                    or job["resources"]!=[run["resources"]["solidworks"]]
                    or job["tool_version"]!=plan["source_revision"]
                    or definitions[row["decode"]]["kind"]!="catalogue.decode"
                    or capture not in definitions[row["decode"]]["depends_on"]
                    or set(job.get("depends_on",[]))!=(parents if expected_doc else set())
                    or set(definitions[row["decode"]]["depends_on"])!=({capture}|parents)):
                raise ValueError("assembly capture or decoder binding changed")
        return dict(status="staged" if not resource[0] and not attempts else "owner_managed",
                    directory=str(folder),definitions_sha256=digest(definitions),
                    jobs={job:sorted(row["samples"][0] for row in submissions if job in row["capture"]) for job in captures},
                    hashes=hashes,job_definitions_sha256=owner_pin,source_pin=plan["source_revision"],source_root=str(root),
                    samples=len(samples),capture_jobs=len(captures),decode_jobs=len(decodes),
                    attempts=attempts,resource_available=bool(resource[0]),capture_authorized=False,
                    qualification_role=role,qualification_family=MateFamily(plan),plan_sha256=digest(plan))


def Stage(root,plan,request,catalogue,profile):
    path=Path(profile["path"]).absolute()
    if path.resolve(strict=True)!=path or sha256(path.read_bytes()).hexdigest()!=profile["sha256"]:
        raise ValueError("assembly host pin differs")
    host=read_record(path)
    if host.get("verification_mode")!="fresh_process" or "desktop_workers" in host:
        raise ValueError("assembly staging requires a serial fresh process host")
    role=MateRole(plan)
    key=digest([plan,profile["sha256"]])
    base=request.parent.parent.parent/"Rules"/("AssemblyMateControls" if role else "AssemblyControls")
    if base.resolve()!=base or base.is_relative_to(root):
        raise ValueError("assembly controller location is not external")
    folder=base/key
    base.mkdir(parents=True,exist_ok=True)
    if folder.resolve()!=folder:
        raise ValueError("assembly staging path redirected")
    if not folder.exists():
        RunAuthorBatch(folder,root,plan["source_revision"],{"solidworks":catalogue},1200,None,
                       CasePath=request,HostPath=path,Workers=1,StageAssembly=True)
    controller=Inspect(folder,root,plan,host)
    if "owner_policy" in profile:
        try:
            Reserve(controller,profile)
            controller["reservation"]=dict(status="fenced",policy_sha256=profile["owner_policy"]["sha256"],
                                            cases=4,capture_authorized=False)
        except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,sqlite3.Error) as exc:
            controller["reservation"]=dict(status="held",reason=str(exc)[:280],capture_authorized=False)
    return controller

def Reserve(controller,profile):
    import sys
    here=Path(__file__).resolve().parent
    sys.path[:0]=[str(here),str(here/"Independent")]
    from HeldCohortAllowance import HeldCohortAllowance
    from HeldCaptureFence import Installed,Install,CheckBacking
    from Ledger import Ledger
    binding=profile["owner_policy"]
    path=Path(binding["path"]).absolute()
    pin=binding["sha256"]
    if path.resolve(strict=True)!=path or sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError("assembly owner policy changed")
    policy=read_record(path)
    folder=Path(controller["directory"])
    if (policy["run"]!=str(folder) or policy["source_revision"]!=controller["source_pin"]
            or policy["case_budget"]!=4 or policy["source_root"]!=controller["source_root"]
            or any(policy[k]!=controller[k] for k in ("jobs","hashes","job_definitions_sha256"))
            or Path(policy["host"]["path"]).absolute()!=Path(profile["path"]).absolute()
            or policy["host"]["sha256"]!=profile["sha256"]):
        raise ValueError("assembly policy differs from staged owner")
    with HoldCatalogue(folder):
        with Ledger(folder/"Store") as state:
            if Installed(state):
                CheckBacking(state)
                meta=state.db.execute("SELECT policy_path,policy_sha256 FROM held_capture_meta").fetchone()
                jobs={r[0] for r in state.db.execute("SELECT job_id FROM held_capture_jobs")}
                if tuple(meta)!=(str(path),pin) or jobs!=set(policy["jobs"]):
                    raise ValueError("assembly fence belongs to another owner")
                return
        if controller["status"]!="staged":
            raise ValueError("assembly requires an idle staged controller")
        directory=Path(policy["allowance_directory"])
        with closing(HeldCohortAllowance(path,pin,directory)) as owner:
            receipt=owner.reserve_assembly()
        with Ledger(folder/"Store") as state:
            Install(state,path,pin,directory,receipt["jobs"])
            CheckBacking(state)
