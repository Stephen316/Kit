# SPDX-License-Identifier: MIT
"""Prepare and reserve qualification controls without dispatching native capture."""
import json
import sqlite3
import stat
from contextlib import closing,contextmanager
from hashlib import sha256
from os import fsync
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaseEvidence import ControlTokens
from HoleDepthChallenge import Replay
from HoleDepthRequest import ValidateRequest,ValidateMeasurements

ROLES=("training_a","training_b","validation_a","validation_b")

def Plan(plan,pin):
    return {row["role"]:row for row in Replay(plan,pin)["cases"]}
from OperationFields import Require
from ProgressCapture import Guard,Read,ValidReport,Worktree
from Records import canonical,digest


FEATURE="family:holes:simple-hole"
RECIPE="hole-depth-qualification"


def Prepare(plan,plan_pin,budget):
    rows=Plan(plan,plan_pin)
    Require(type(budget) is int and 0<=budget<=4,"invalid fixed qualification budget")
    requests={}
    for role in ROLES:
        row=rows[role];case=row["case"]
        Require(ValidateSolid(case)==case and set(ControlTokens(case))==set(row["tokens"]),"qualification case changed")
        requests[role]=dict(case=case,feature=FEATURE,snapshot=plan["snapshot"],
                            discriminator="hole-depth:"+plan_pin+":"+role)
    for request in requests.values(): ValidateRequest(request,plan,plan_pin)
    return dict(schema=1,plan=plan,plan_sha256=plan_pin,revision=plan["source_revision"],build=plan["build"],
                snapshot=plan["snapshot"],budget=budget,requests=requests,status="prepared",capture_authorized=False)


def Scope(profile,prepared):
    budget=profile.get("capture_budget")
    Require(type(budget) is int and 0<budget<=4 and prepared["budget"]==budget,"invalid fixed qualification budget")
    Require(profile.get("qualification_only") is True,"qualification owner is not enabled")
    config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
    Require(type(settings.get("hole_depth_qualification_budget")) is int
            and settings["hole_depth_qualification_budget"]==budget,"qualification budget is not configured")
    root=Path(settings["capture_root"]).absolute()
    Require(root.resolve(strict=True)==root and root==Path(__file__).resolve().parents[5]
            and settings["capture_revision"]==prepared["revision"],"qualification source changed")
    Worktree(root,prepared["revision"])
    host=Path(settings["host"]).absolute();native=Read(host,settings["host_sha256"])
    Require(native.get("verification_mode")=="fresh_process" and type(native.get("desktop_workers")) is int
            and native["desktop_workers"]>0 and not native.get("routine_queue"),"qualification host lacks independent reopen")
    Guard(config,prepared["snapshot"],FEATURE,RECIPE)
    output=Path(profile["directory"]).absolute();claims=(config.parent/"ProgressCapture").absolute()
    Require(output.resolve(strict=True)==output and claims.resolve(strict=True)==claims and output.is_dir() and claims.is_dir()
            and not output.is_relative_to(root) and not output.is_relative_to(claims),"qualification directories changed")
    owner=claims/"Owner.sqlite3";Require(owner.resolve(strict=True)==owner,"qualification owner lock unavailable");CheckFile(owner)
    store=Path(profile["store_path"]).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    return dict(config=config,settings=settings,root=root,host=host,native=native,output=output,claims=claims,owner=owner,store=store)


def Check(profile,prepared,scope):
    Require(Prepare(prepared["plan"],prepared["plan_sha256"],prepared["budget"])==prepared,"qualification requests changed")
    Require(Read(scope["config"],profile["sha256"])==scope["settings"]
            and Read(scope["host"],scope["settings"]["host_sha256"])==scope["native"],"qualification host or config changed")
    Guard(scope["config"],prepared["snapshot"],FEATURE,RECIPE);Worktree(scope["root"],prepared["revision"])


def Exposed(store):
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True)) as db:
        return {r[0] for r in db.execute("SELECT DISTINCT token FROM exposure")}


def WriteNew(path,value):
    Require(not path.exists() and not path.is_symlink(),"qualification claim already exists")
    raw=(json.dumps(value,sort_keys=True,allow_nan=False)+"\n").encode("utf-8")
    with path.open("xb") as stream:
        stream.write(raw);stream.flush();fsync(stream.fileno())
    return sha256(raw).hexdigest()


@contextmanager
def Locked(scope):
    with closing(sqlite3.connect(scope["owner"].as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        try:yield
        finally:owner.execute("ROLLBACK")


def CheckFile(path,missing=False):
    try:attrs=path.lstat()
    except FileNotFoundError:
        Require(missing,"qualification owner file missing");return
    Require(stat.S_ISREG(attrs.st_mode) and attrs.st_nlink==1
            and not (getattr(attrs,"st_file_attributes",0)&0x400),"redirected qualification owner file")


def LedgerPath(scope):
    path=scope["claims"]/"HoleDepthOwner.sqlite3"
    CheckFile(path,missing=True)
    for suffix in ("-journal","-shm","-wal"):CheckFile(path.with_name(path.name+suffix),missing=True)
    return path


def Allowance(profile,prepared,scope):
    return dict(schema=1,plan_sha256=prepared["plan_sha256"],revision=prepared["revision"],build=prepared["build"],
                snapshot=prepared["snapshot"],budget=prepared["budget"],requests_sha256=digest(prepared["requests"]),
                config=str(scope["config"]),config_sha256=profile["sha256"],capture_root=str(scope["root"]),
                host=str(scope["host"]),host_sha256=scope["settings"]["host_sha256"],
                output=str(scope["output"]),store=str(scope["store"]))


def CheckConflicts(scope,tokens,ignored=()):
    ignored=set(ignored)
    for path in scope["claims"].glob("*.json"):
        if path.name in ignored:continue
        Require(path.resolve(strict=True)==path,"redirected qualification claim");CheckFile(path)
        raw=path.read_bytes()
        try:claim=json.loads(raw)
        except (ValueError,TypeError):
            Require(RECIPE.encode() not in raw,"malformed relevant qualification claim")
            continue
        case=claim.get("normalized") if isinstance(claim,dict) else None
        if isinstance(case,dict) and case.get("recipe")==RECIPE:
            Require(set(tokens).isdisjoint(ControlTokens(case)),"qualification cases overlap existing claim")


def CheckClaims(scope,prepared):
    rows=Plan(prepared["plan"],prepared["plan_sha256"]);reserved=set().union(*(set(row["tokens"]) for row in rows.values()))
    Require(reserved.isdisjoint(Exposed(scope["store"])),"qualification cases already exposed")
    CheckConflicts(scope,reserved)
    for role,row in rows.items():
        path=scope["claims"]/(row["case_sha256"]+".json")
        Require(not path.exists() and not path.is_symlink(),"qualification case already claimed")


def Reserve(profile,prepared):
    if profile.get("capture_budget")==0:return dict(status="held",reason="zero capture budget",capture_authorized=False)
    scope=Scope(profile,prepared);Check(profile,prepared,scope);path=LedgerPath(scope);allowance=canonical(Allowance(profile,prepared,scope))
    with Locked(scope):
        Check(profile,prepared,scope)
        if path.exists():
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
                used=LoadRows(db,prepared,scope,profile)
                Require(all(v[0]=="complete" for v in used.values()),"charged qualification requires owner recovery")
            return dict(status="reserved",plan_sha256=prepared["plan_sha256"],capture_authorized=False)
        CheckClaims(scope,prepared)
        with closing(sqlite3.connect(path.as_uri()+"?mode=rwc",uri=True,timeout=0,isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("CREATE TABLE allowance (id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)")
                db.execute("CREATE TABLE calls (role TEXT PRIMARY KEY, request TEXT NOT NULL, state TEXT NOT NULL, claim TEXT, report TEXT)")
                db.execute("INSERT INTO allowance VALUES (1,?)",(allowance,));db.execute("COMMIT")
            except BaseException:db.execute("ROLLBACK");raise
    return dict(status="reserved",plan_sha256=prepared["plan_sha256"],capture_authorized=False)


def LoadRows(db,prepared,scope,profile):
    row=db.execute("SELECT body FROM allowance WHERE id=1").fetchone()
    Require(row is not None and row[0]==canonical(Allowance(profile,prepared,scope)),"qualification allowance changed")
    rows=db.execute("SELECT role,request,state,claim,report FROM calls").fetchall();used={}
    for role,pin,state,claim,report in rows:
        Require(role in ROLES and role not in used and pin==digest(prepared["requests"][role])
                and state in ("charged","complete"),"qualification ledger changed")
        if state=="complete":
            Require(isinstance(claim,str) and isinstance(report,str),"qualification completed receipt missing")
            row=Plan(prepared["plan"],prepared["plan_sha256"])[role]
            claim_path=scope["claims"]/(row["case_sha256"]+".json");report_path=scope["output"]/role/"Report.json"
            CheckFile(claim_path);CheckFile(report_path);Read(claim_path,claim);Read(report_path,report)
        used[role]=(state,claim,report)
    Require(len(used)<=prepared["budget"] and [role for role in ROLES if role in used]==list(ROLES[:len(used)]),"qualification role order or budget changed")
    return used


def Charge(profile,prepared,role,model_path=None,model_file_sha256=None):
    if profile.get("capture_budget")==0:return dict(status="held",reason="zero capture budget",capture_authorized=False)
    Require(role in ROLES,"unknown qualification role");scope=Scope(profile,prepared);path=LedgerPath(scope)
    Require(scope["settings"].get("hole_depth_qualification_capture_authorized") is True,"depth qualification capture is not explicitly enabled")
    Require(path.resolve(strict=True)==path,"qualification reservation missing")
    with Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            Check(profile,prepared,scope);used=LoadRows(db,prepared,scope,profile)
            Require(all(v[0]=="complete" for v in used.values()),"charged qualification requires owner recovery")
            if role in used:
                db.execute("COMMIT");return dict(status="complete",role=role,capture_authorized=False)
            Require(len(used)<prepared["budget"] and role==ROLES[len(used)],"qualification order or budget exhausted")
            rows=Plan(prepared["plan"],prepared["plan_sha256"]);row=rows[role]
            Require(set(row["tokens"]).isdisjoint(Exposed(scope["store"])),"qualification case already exposed")
            CheckConflicts(scope,row["tokens"],(rows[r]["case_sha256"]+".json" for r in used))
            if role in ROLES[2:]:
                Require(model_path is not None and model_file_sha256 is not None,"frozen depth training model required")
                model_path=Path(model_path).absolute();CheckFile(model_path)
                model=Read(model_path,model_file_sha256);frozen=model["frozen"]
                Require(model["sha256"]==digest(frozen),"depth training model digest differs")
                receipts={r:dict(folder=str(scope["output"]/r),claim_sha256=used[r][1],report_sha256=used[r][2]) for r in ROLES[:2]}
                from HoleDepthLearning import Train
                verified=Train(prepared["plan"],prepared["plan_sha256"],receipts,scope["settings"]["host_sha256"],scope["root"],scope["claims"],scope["store"])
                Require(verified==frozen,"depth training model failed revalidation")
            claim_path=scope["claims"]/(row["case_sha256"]+".json");folder=scope["output"]/role
            Require(not claim_path.exists() and not claim_path.is_symlink() and not folder.exists() and not folder.is_symlink(),"qualification target already exists")
            Check(profile,prepared,scope)
            db.execute("INSERT INTO calls VALUES (?,?, 'charged',NULL,NULL)",(role,digest(prepared["requests"][role])));db.execute("COMMIT")
        except BaseException:db.execute("ROLLBACK");raise
        Check(profile,prepared,scope)
        folder.mkdir();Require(folder.resolve(strict=True)==folder,"redirected qualification folder")
        request=prepared["requests"][role];case=request["case"]
        admission=dict(case=case,request=request,normalized=case,revision=prepared["revision"],host_sha256=scope["settings"]["host_sha256"])
        claim=dict(admission,folder=str(folder));claim_pin=WriteNew(claim_path,claim);WriteNew(folder/"Admission.json",admission)
    return dict(status="charged",role=role,folder=str(folder),claim_sha256=claim_pin,request=request,capture_authorized=False)


def Complete(profile,prepared,role):
    if profile.get("capture_budget")==0:return dict(status="held",reason="zero capture budget",capture_authorized=False)
    scope=Scope(profile,prepared);path=LedgerPath(scope);Require(path.resolve(strict=True)==path,"qualification reservation missing")
    with Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            Check(profile,prepared,scope);used=LoadRows(db,prepared,scope,profile)
            Require(role in used and used[role][0]=="charged","qualification role is not charged")
            row=Plan(prepared["plan"],prepared["plan_sha256"])[role];folder=scope["output"]/role
            claim_path=scope["claims"]/(row["case_sha256"]+".json");claim=Read(claim_path);claim_raw=claim_path.read_bytes()
            Require(claim["request"]==prepared["requests"][role] and claim["normalized"]==row["case"]
                    and claim["revision"]==prepared["revision"] and claim["host_sha256"]==scope["settings"]["host_sha256"]
                    and Path(claim["folder"])==folder and Read(folder/"Admission.json")=={k:v for k,v in claim.items() if k!="folder"},"qualification claim differs")
            report_path=folder/"Report.json";CheckFile(report_path);report=Read(report_path);report_raw=report_path.read_bytes()
            ValidReport(report,folder,row["case"])
            Require(report["measurements"]["configured_case"]==row["case"] and report["measurements"]["exact_application_build"]==prepared["build"],"qualification report differs")
            ValidateMeasurements(report,row)
            Require(claim_path.read_bytes()==claim_raw and report_path.read_bytes()==report_raw,"qualification receipt changed")
            Check(profile,prepared,scope)
            claim_pin=sha256(claim_raw).hexdigest();report_pin=sha256(report_raw).hexdigest()
            changed=db.execute("UPDATE calls SET state='complete',claim=?,report=? WHERE role=? AND state='charged'",(claim_pin,report_pin,role)).rowcount
            Require(changed==1,"qualification charge changed");db.execute("COMMIT")
        except BaseException:db.execute("ROLLBACK");raise
    return dict(status="complete",role=role,receipt=dict(folder=str(folder),claim_sha256=claim_pin,report_sha256=report_pin),capture_authorized=False)


def Evidence(profile,prepared,validate=False):
    scope=Scope(profile,prepared);path=LedgerPath(scope);Require(path.resolve(strict=True)==path,"qualification reservation missing")
    with Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        Check(profile,prepared,scope);used=LoadRows(db,prepared,scope,profile)
        roles=ROLES if validate else ROLES[:2]
        Require(all(r in used and used[r][0]=="complete" for r in roles),"depth role evidence incomplete")
        receipts={r:dict(folder=str(scope["output"]/r),claim_sha256=used[r][1],report_sha256=used[r][2]) for r in roles}
        for r in roles:
            row=Plan(prepared["plan"],prepared["plan_sha256"])[r];folder=scope["output"]/r
            report=Read(folder/"Report.json",receipts[r]["report_sha256"])
            ValidReport(report,folder,row["case"]);ValidateMeasurements(report,row)
        from HoleDepthLearning import Train,Validate
        args=(prepared["plan"],prepared["plan_sha256"])
        context=(scope["settings"]["host_sha256"],scope["root"],scope["claims"],scope["store"])
        training={r:receipts[r] for r in ROLES[:2]};frozen=Train(*args,training,*context);pin=digest(frozen)
        result=dict(frozen=frozen,sha256=pin,capture_authorized=False)
        if validate:
            validation={r:receipts[r] for r in ROLES[2:]}
            result["validation"]=Validate(*args,validation,*context,frozen,pin)
        Check(profile,prepared,scope)
        Require(LoadRows(db,prepared,scope,profile)==used,"depth role receipts changed")
        return result
