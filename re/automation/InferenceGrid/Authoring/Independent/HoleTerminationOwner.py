# SPDX-License-Identifier: MIT
"""Guard a fixed independent hole termination qualification allowance."""
import json
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads
from CaseEvidence import ControlTokens
from HoleDepthOwner import CheckFile,Exposed,Locked,WriteNew
from HoleTerminationTransfer import Learn,ReplayValidation
from HoleTerminationValidation import Validate,ROLES
from OperationFields import Require
from ProgressCapture import Guard,Read,ValidReport,Worktree
from Records import canonical,digest

FEATURE="family:holes:simple-hole"
RECIPE="hole-simple"


def Pin(value):
    return isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value)


def Prepare(plan,pin,training,budget):
    rows=ReplayValidation(plan,pin,training)["cases"]
    Require(type(budget) is int and 0<=budget<=2,"invalid termination budget")
    requests={row["role"]:dict(case=row["case"],feature=FEATURE,snapshot=plan["snapshot"],
                               discriminator="hole-termination:"+pin+":"+row["role"]) for row in rows}
    return dict(schema=1,plan=plan,plan_sha256=pin,training=training,revision=plan["source_revision"],
                snapshot=plan["snapshot"],build=plan["build"],budget=budget,requests=requests,status="prepared",capture_authorized=False)


def Scope(profile,prepared):
    budget=profile.get("capture_budget")
    Require(type(budget) is int and 0<budget<=2 and budget==prepared["budget"] and profile.get("qualification_only") is True,"termination owner inactive")
    config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
    Require(type(settings.get("hole_termination_qualification_budget")) is int and settings["hole_termination_qualification_budget"]==budget,"termination budget not configured")
    root=Path(settings["capture_root"]).absolute()
    Require(root.resolve(strict=True)==root and root==Path(__file__).resolve().parents[5] and settings["capture_revision"]==prepared["revision"],"termination source changed")
    Worktree(root,prepared["revision"])
    host=Path(settings["host"]).absolute();native=Read(host,settings["host_sha256"])
    Require(native.get("verification_mode")=="fresh_process" and type(native.get("desktop_workers")) is int and native["desktop_workers"]>0 and not native.get("routine_queue"),"termination host lacks independent reopen")
    Guard(config,prepared["snapshot"],FEATURE,RECIPE)
    output=Path(profile["directory"]).absolute();claims=(config.parent/"ProgressCapture").absolute()
    Require(output.resolve(strict=True)==output and claims.resolve(strict=True)==claims and output.is_dir() and claims.is_dir()
            and not output.is_relative_to(root) and not output.is_relative_to(claims),"termination owner directories changed")
    owner=claims/"Owner.sqlite3";Require(owner.resolve(strict=True)==owner,"termination owner lock unavailable");CheckFile(owner)
    store=Path(profile["store_path"]).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    return dict(config=config,settings=settings,root=root,host=host,native=native,output=output,claims=claims,owner=owner,store=store)


def Check(profile,prepared,scope):
    Require(Prepare(prepared["plan"],prepared["plan_sha256"],prepared["training"],prepared["budget"])==prepared,"termination requests changed")
    Require(Read(scope["config"],profile["sha256"])==scope["settings"] and Read(scope["host"],scope["settings"]["host_sha256"])==scope["native"],"termination host or config changed")
    Guard(scope["config"],prepared["snapshot"],FEATURE,RECIPE);Worktree(scope["root"],prepared["revision"])


def LedgerPath(scope):
    path=scope["claims"]/"HoleTerminationOwner.sqlite3";CheckFile(path,missing=True)
    for suffix in ("-journal","-shm","-wal"):CheckFile(path.with_name(path.name+suffix),missing=True)
    return path


def Allowance(profile,prepared,scope,sources):
    return dict(schema=1,plan_sha256=prepared["plan_sha256"],training_sha256=digest(prepared["training"]),
        requests_sha256=digest(prepared["requests"]),revision=prepared["revision"],build=prepared["build"],snapshot=prepared["snapshot"],budget=prepared["budget"],
        config=str(scope["config"]),config_sha256=profile["sha256"],capture_root=str(scope["root"]),host=str(scope["host"]),
        host_sha256=scope["settings"]["host_sha256"],output=str(scope["output"]),store=str(scope["store"]),sources=sources)


def Conflicts(scope,tokens,ignored=()):
    for path in scope["claims"].glob("*.json"):
        if path.name in ignored:continue
        Require(path.resolve(strict=True)==path,"redirected claim");CheckFile(path);raw=path.read_bytes()
        try:claim=json.loads(raw)
        except (ValueError,TypeError):
            Require(RECIPE.encode() not in raw,"malformed relevant termination claim");continue
        case=claim.get("normalized") if isinstance(claim,dict) else None
        if isinstance(case,dict) and case.get("recipe")==RECIPE:
            Require(set(tokens).isdisjoint(ControlTokens(case)),"termination case already claimed")


def Rows(db,profile,prepared,scope,sources):
    row=db.execute("SELECT body FROM allowance WHERE id=1").fetchone()
    Require(row is not None and row[0]==canonical(Allowance(profile,prepared,scope,sources)),"termination allowance changed")
    used={};controls={r["role"]:r for r in prepared["plan"]["cases"]}
    for role,request,state,claim,report in db.execute("SELECT role,request,state,claim,report FROM calls"):
        Require(role in ROLES and role not in used and request==digest(prepared["requests"][role]) and state in ("charged","complete"),"termination ledger changed")
        if state=="complete":
            Require(Pin(claim) and Pin(report),"termination receipt pins missing")
            Read(scope["claims"]/(controls[role]["case_sha256"]+".json"),claim);Read(scope["output"]/role/"Report.json",report)
        used[role]=(state,claim,report)
    Require(len(used)<=prepared["budget"] and [r for r in ROLES if r in used]==list(ROLES[:len(used)]),"termination role order changed")
    return used


def Training(profile,prepared,scope):
    p=prepared["plan"];training=prepared["training"]
    Require(Learn(scope["store"],p["baseline"],p["build"],training["forbidden_tokens"])==training,"termination training replay changed")


def Reserve(profile,prepared,sources):
    if profile.get("capture_budget")==0:return dict(status="held",reason="zero capture budget",capture_authorized=False)
    Require(isinstance(sources,list) and sources and len(set(sources))==len(sources) and all(Pin(s) for s in sources),"invalid termination source roster")
    scope=Scope(profile,prepared);Check(profile,prepared,scope);Training(profile,prepared,scope)
    path=LedgerPath(scope);manifest=scope["output"]/"HoleTerminationPrepared.json";expected=dict(prepared=prepared,sources=sources)
    with Locked(scope):
        Check(profile,prepared,scope)
        if path.exists():
            CheckFile(manifest);Require(Read(manifest)==expected,"termination frozen manifest changed")
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:used=Rows(db,profile,prepared,scope,sources)
            Require(all(v[0]=="complete" for v in used.values()),"charged termination requires owner recovery")
            return dict(status="reserved",plan_sha256=prepared["plan_sha256"],capture_authorized=False)
        Require(not manifest.exists() and not manifest.is_symlink(),"termination manifest exists without allowance")
        for prior in scope["claims"].glob("*.json"):
            Require(prior.resolve(strict=True)==prior,"redirected termination claim");CheckFile(prior)
            Require(b"hole-termination:" not in prior.read_bytes(),"termination claim exists without allowance")
        tokens=set().union(*(set(row["tokens"]) for row in prepared["plan"]["cases"]))
        Require(tokens.isdisjoint(Exposed(scope["store"])) and tokens.isdisjoint(prepared["training"]["excluded_tokens"]),"termination controls already exposed")
        Conflicts(scope,tokens)
        for row in prepared["plan"]["cases"]:
            target=scope["claims"]/(row["case_sha256"]+".json");Require(not target.exists() and not target.is_symlink(),"termination claim exists")
        WriteNew(manifest,expected)
        with closing(sqlite3.connect(path.as_uri()+"?mode=rwc",uri=True,timeout=0,isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("CREATE TABLE allowance (id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)")
                db.execute("CREATE TABLE calls (role TEXT PRIMARY KEY, request TEXT NOT NULL, state TEXT NOT NULL, claim TEXT, report TEXT)")
                db.execute("INSERT INTO allowance VALUES (1,?)",(canonical(Allowance(profile,prepared,scope,sources)),));db.execute("COMMIT")
            except BaseException:db.execute("ROLLBACK");raise
    return dict(status="reserved",plan_sha256=prepared["plan_sha256"],capture_authorized=False)


def Charge(profile,prepared,sources,role):
    if profile.get("capture_budget")==0:return dict(status="held",reason="zero capture budget",capture_authorized=False)
    Require(role in ROLES,"unknown termination role");scope=Scope(profile,prepared);Require(scope["settings"].get("hole_termination_qualification_capture_authorized") is True,"termination capture not explicitly enabled")
    path=LedgerPath(scope);Require(path.resolve(strict=True)==path,"termination reservation missing")
    with Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            Check(profile,prepared,scope);Training(profile,prepared,scope)
            Require(Read(scope["output"]/"HoleTerminationPrepared.json")==dict(prepared=prepared,sources=sources),"termination manifest changed")
            used=Rows(db,profile,prepared,scope,sources);Require(all(v[0]=="complete" for v in used.values()),"charged termination requires owner recovery")
            if role in used:db.execute("COMMIT");return dict(status="complete",role=role,capture_authorized=False)
            Require(len(used)<prepared["budget"] and role==ROLES[len(used)],"termination order or budget exhausted")
            controls={r["role"]:r for r in prepared["plan"]["cases"]};row=controls[role]
            Require(set(row["tokens"]).isdisjoint(Exposed(scope["store"])),"termination case already exposed")
            Conflicts(scope,row["tokens"],{controls[r]["case_sha256"]+".json" for r in used})
            claim_path=scope["claims"]/(row["case_sha256"]+".json");folder=scope["output"]/role
            Require(not claim_path.exists() and not claim_path.is_symlink() and not folder.exists() and not folder.is_symlink(),"termination target already exists")
            Check(profile,prepared,scope);db.execute("INSERT INTO calls VALUES (?,?, 'charged',NULL,NULL)",(role,digest(prepared["requests"][role])));db.execute("COMMIT")
        except BaseException:db.execute("ROLLBACK");raise
        Check(profile,prepared,scope);folder.mkdir();Require(folder.resolve(strict=True)==folder,"redirected termination folder")
        request=prepared["requests"][role];case=request["case"]
        admission=dict(case=case,request=request,normalized=case,revision=prepared["revision"],host_sha256=scope["settings"]["host_sha256"])
        claim=dict(admission,folder=str(folder));claim_pin=WriteNew(claim_path,claim);WriteNew(folder/"Admission.json",admission)
    return dict(status="charged",role=role,folder=str(folder),claim_sha256=claim_pin,request=request,capture_authorized=False)


def Complete(profile,prepared,sources,role):
    if profile.get("capture_budget")==0:return dict(status="held",reason="zero capture budget",capture_authorized=False)
    scope=Scope(profile,prepared);path=LedgerPath(scope);Require(path.resolve(strict=True)==path,"termination reservation missing")
    with Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            Check(profile,prepared,scope);Require(Read(scope["output"] / "HoleTerminationPrepared.json")==dict(prepared=prepared,sources=sources),"termination manifest changed")
            used=Rows(db,profile,prepared,scope,sources)
            Require(role in used and used[role][0]=="charged","termination role is not charged")
            row=next(r for r in prepared["plan"]["cases"] if r["role"]==role);folder=scope["output"]/role
            claim_path=scope["claims"]/(row["case_sha256"]+".json");CheckFile(claim_path);CheckFile(folder/"Admission.json")
            claim=Read(claim_path);claim_raw=claim_path.read_bytes()
            Require(claim["request"]==prepared["requests"][role] and claim["normalized"]==row["case"] and claim["revision"]==prepared["revision"]
                    and claim["host_sha256"]==scope["settings"]["host_sha256"] and Path(claim["folder"])==folder
                    and Read(folder/"Admission.json")=={k:v for k,v in claim.items() if k!="folder"},"termination claim differs")
            report_path=folder/"Report.json";CheckFile(report_path);report=Read(report_path);report_raw=report_path.read_bytes()
            ValidReport(report,folder,row["case"]);Require(report["measurements"]["configured_case"]==row["case"] and report["measurements"]["exact_application_build"]==prepared["build"],"termination report differs")
            CheckSolidReads(row["case"],report["measurements"]["observations"])
            Require(claim_path.read_bytes()==claim_raw and report_path.read_bytes()==report_raw,"termination receipt changed")
            Check(profile,prepared,scope);claim_pin=sha256(claim_raw).hexdigest();report_pin=sha256(report_raw).hexdigest()
            changed=db.execute("UPDATE calls SET state='complete',claim=?,report=? WHERE role=? AND state='charged'",(claim_pin,report_pin,role)).rowcount
            Require(changed==1,"termination charge changed");db.execute("COMMIT")
        except BaseException:db.execute("ROLLBACK");raise
    return dict(status="complete",role=role,receipt=dict(folder=str(folder),claim_sha256=claim_pin,report_sha256=report_pin),capture_authorized=False)


def Evidence(profile,prepared,sources):
    scope=Scope(profile,prepared);path=LedgerPath(scope);Require(path.resolve(strict=True)==path,"termination reservation missing")
    with Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        CheckFile(scope["output"] / "HoleTerminationPrepared.json")
        Check(profile,prepared,scope);Require(Read(scope["output"] / "HoleTerminationPrepared.json")==dict(prepared=prepared,sources=sources),"termination manifest changed")
        used=Rows(db,profile,prepared,scope,sources)
        Require(all(r in used and used[r][0]=="complete" for r in ROLES),"termination validation controls incomplete")
        receipts={r:dict(folder=str(scope["output"]/r),claim_sha256=used[r][1],report_sha256=used[r][2]) for r in ROLES}
        proof=Validate(prepared["plan"],prepared["plan_sha256"],prepared["training"],receipts,scope["settings"]["host_sha256"],scope["root"],scope["claims"],scope["store"])
        Check(profile,prepared,scope);Require(Rows(db,profile,prepared,scope,sources)==used,"termination receipts changed")
        return dict(proof=proof,sha256=digest(proof),capture_authorized=False)
