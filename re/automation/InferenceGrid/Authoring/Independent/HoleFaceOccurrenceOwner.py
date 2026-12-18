# SPDX-License-Identifier: MIT
"""Bounded P04 face calibration under the existing progress-capture owner."""
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads
from CaseEvidence import Observe
from CutControlAliases import Tokens
from HoleDepthOwner import CheckFile,Locked
from HoleDepthCycle import WriteOnce
from HoleFaceOccurrenceChallenge import ROLES,FEATURE,Replay,Requests,VerifyTraining,Verify,CheckExposure
from OperationFields import Examples,ReadBytes,Require
from ProgressCapture import Capture,CaseKey,Guard,Read,ValidReport,Worktree
from Records import canonical,digest
from VerifyRules import CheckFrozen

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,sqlite3.Error,subprocess.SubprocessError)


def ClaimName(case):
    return sha256(json.dumps(CaseKey(case),sort_keys=True).encode()).hexdigest()+".json"


def Scope(profile,plan,pin):
    budget=profile.get("capture_budget")
    Require(type(budget) is int and 0<budget<=4 and profile.get("qualification_only") is True,"face calibration owner inactive")
    Replay(plan,pin);config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
    Require(type(settings.get("face_occurrence_calibration_budget")) is int and settings["face_occurrence_calibration_budget"]==budget,
            "face calibration budget differs")
    root=Path(settings["capture_root"]).absolute();Require(root.resolve(strict=True)==root and root==Path(__file__).resolve().parents[5]
            and settings["capture_revision"]==plan["source_revision"],"face calibration checkout differs")
    Worktree(root,plan["source_revision"]);Guard(config,plan["snapshot"],FEATURE,"P04")
    host=Path(settings["host"]).absolute();native=Read(host,settings["host_sha256"])
    Require(native.get("verification_mode")=="fresh_process" and type(native.get("desktop_workers")) is int
            and native["desktop_workers"]>0 and not native.get("routine_queue"),"face calibration host lacks independent reopen")
    output=Path(profile["directory"]).absolute();claims=(config.parent/"ProgressCapture").absolute()
    Require(output.resolve(strict=True)==output and output.is_dir() and claims.resolve(strict=True)==claims and claims.is_dir()
            and not output.is_relative_to(root) and not output.is_relative_to(claims),"face calibration owner directories changed")
    owner=claims/"Owner.sqlite3";Require(owner.resolve(strict=True)==owner,"face owner lock unavailable");CheckFile(owner)
    store=Path(profile["store_path"]).absolute();Require(store.resolve(strict=True)==store,"face exposure store redirected")
    requested_reader=Path(plan["reader"]["root"]).absolute();reader=requested_reader.resolve(strict=True)
    Require(reader==requested_reader,"face working reader redirected");Worktree(reader,plan["reader"]["revision"])
    Require(sha256(ReadBytes(reader/"re/automation/Corpus.json")).hexdigest()==plan["reader"]["manifest_sha256"],"face reader manifest changed")
    return dict(config=config,settings=settings,root=root,host=host,native=native,output=output,claims=claims,owner=owner,store=store,reader=reader)


def Check(profile,plan,pin,scope):
    Replay(plan,pin);Require(Read(scope["config"],profile["sha256"])==scope["settings"]
        and Read(scope["host"],scope["settings"]["host_sha256"])==scope["native"],"face owner configuration changed")
    Guard(scope["config"],plan["snapshot"],FEATURE,"P04");Worktree(scope["root"],plan["source_revision"])
    Worktree(scope["reader"],plan["reader"]["revision"])
    Require(sha256(ReadBytes(scope["reader"]/"re/automation/Corpus.json")).hexdigest()==plan["reader"]["manifest_sha256"],"face reader changed")


def Registry(db,plan,scope):
    row=db.execute("SELECT payload FROM frozen WHERE identity=?",(plan["baseline"],)).fetchone()
    Require(row is not None,"unknown face baseline");record=json.loads(row[0]);Require(digest(record)==plan["baseline"],"face baseline changed")
    CheckFrozen(record)
    status=(scope["config"].parent/"Status.json").resolve(strict=True)
    Require(Path(record["supervisor"]).absolute().parent==scope["config"].parent
            and record["pins"].get(str(status))==plan["snapshot"],"face calibration baseline scope differs")
    exposed={r[0] for r in db.execute("SELECT DISTINCT token FROM exposure")}
    CheckExposure(plan,exposed)
    return exposed


def Claims(scope,ignored=()):
    tokens=set();ignored=set(ignored)
    for path in scope["claims"].glob("*.json"):
        if path.name in ignored:continue
        Require(path.resolve(strict=True)==path,"redirected face claim");CheckFile(path);raw=path.read_bytes()
        try:claim=json.loads(raw)
        except (ValueError,TypeError):
            Require(b'"P04"' not in raw,"malformed relevant P04 claim");continue
        case=claim.get("normalized") if isinstance(claim,dict) else None
        if isinstance(case,dict) and case.get("recipe")=="P04":tokens.update(Tokens(case))
    return tokens


def LedgerPath(scope):
    path=scope["output"]/"FaceOccurrenceOwner.sqlite3"
    for suffix in ("","-journal","-wal","-shm"):CheckFile(path.with_name(path.name+suffix),missing=True)
    return path


def Frozen(profile,plan,pin,scope):
    return dict(schema=1,plan=plan,plan_sha256=pin,requests=Requests(plan,pin)["requests"],budget=profile["capture_budget"],
                config=str(scope["config"]),config_sha256=profile["sha256"],host=str(scope["host"]),host_sha256=scope["settings"]["host_sha256"],
                capture_root=str(scope["root"]),directory=str(scope["output"]),store=str(scope["store"]),capture_authorized=False)


def Rows(db,frozen):
    row=db.execute("SELECT body FROM allowance WHERE id=1").fetchone()
    Require(row is not None and row[0]==canonical(frozen),"face allowance changed")
    used={}
    for role,request,state,claim,report in db.execute("SELECT role,request,state,claim,report FROM calls"):
        Require(role in ROLES and role not in used and request==digest(frozen["requests"][role]) and state in ("charged","complete"),"face ledger changed")
        if state=="complete":Require(isinstance(claim,str) and len(claim)==64 and isinstance(report,str) and len(report)==64,"face receipt pins missing")
        used[role]=(state,claim,report)
    Require(len(used)<=frozen["budget"] and [r for r in ROLES if r in used]==list(ROLES[:len(used)]),"face role order or budget changed")
    return used


def Seal(scope,frozen,role,claim_pin=None,report_pin=None):
    request=frozen["requests"][role];folder=scope["output"]/role;claim_path=scope["claims"]/ClaimName(request["case"])
    if not claim_path.exists():
        Require(not (folder/"Report.json").exists(),"face report lacks native owner claim");return None
    CheckFile(claim_path);claim=Read(claim_path,claim_pin)
    Require(Path(claim["folder"])==folder and claim["request"]==request and claim["case"]==claim["normalized"]==request["case"]
            and claim["revision"]==frozen["plan"]["source_revision"] and claim["host_sha256"]==scope["settings"]["host_sha256"],"face claim differs")
    report_path=folder/"Report.json"
    if not report_path.exists():return None
    CheckFile(report_path);report=Read(report_path,report_pin);ValidReport(report,folder,request["case"])
    Require(report["measurements"]["configured_case"]==request["case"] and report["measurements"]["exact_application_build"]==frozen["plan"]["build"]
            and Read(folder/"ProgressCaptureRequest.json")==request and dict(Read(folder/"Admission.json"),folder=str(folder))==claim,"face native report differs")
    CheckSolidReads(request["case"],report["measurements"]["observations"])
    return dict(folder=folder,claim_sha256=sha256(ReadBytes(claim_path)).hexdigest(),report_sha256=sha256(ReadBytes(report_path)).hexdigest(),report=report)


def Cases(plan,scope,frozen,used,roles):
    sys.path.insert(0,str(scope["reader"]/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(scope["reader"]/"src"),"wrong face reader")
    from convert.adapters.solidworks import SldprtArchive
    cases={}
    for role in roles:
        Require(role in used and used[role][0]=="complete","face calibration role incomplete")
        seal=Seal(scope,frozen,role,used[role][1],used[role][2]);Require(seal is not None,"face seal missing")
        report=seal["report"];archives={a["file"]:ReadBytes(Path(a["path"])) for a in report["archives"]}
        Require(len(archives)==len(report["archives"]),"duplicate face archives")
        checkpoint=digest(report);samples=Examples(report["measurements"],archives,checkpoint,observer=Observe)
        tokens=set(Tokens(frozen["requests"][role]["case"]))|{"checkpoint:"+checkpoint}
        for sample in samples:
            tokens.add("archive:"+sample["source"]);data=SldprtArchive.from_bytes(sample["raw"]).require("Contents/Config-0-ResolvedFeatures")
            tokens.add("resolved:"+sha256(data).hexdigest())
        cases[role]=dict(case=frozen["requests"][role]["case"],tokens=sorted(tokens),samples=samples)
    return cases


def Training(plan,pin,scope,frozen,used,exposed,claims):
    marker=scope["output"]/"FaceOccurrenceTrainingAttempt.json";path=scope["output"]/"FaceOccurrenceTraining.json"
    stamp=dict(plan_sha256=pin,receipts={r:dict(claim_sha256=used[r][1],report_sha256=used[r][2]) for r in ROLES[:2]})
    if not path.exists():
        Require(not marker.exists() and not marker.is_symlink(),"interrupted face training requires owner recovery");WriteOnce(marker,stamp)
    else:
        CheckFile(marker);CheckFile(path);Require(Read(marker)==stamp,"face training marker changed")
    cases=Cases(plan,scope,frozen,used,ROLES[:2]);training=VerifyTraining(plan,pin,cases,exposed,claims)
    result=dict(frozen=training,sha256=digest(training));file_pin=WriteOnce(path,result)
    return dict(value=result,path=str(path),file_sha256=file_pin)


def Qualification(plan,pin,scope,frozen,used,exposed,claims,training):
    marker=scope["output"]/"FaceOccurrenceValidationAttempt.json";path=scope["output"]/"FaceOccurrenceCalibration.json"
    stamp=dict(plan_sha256=pin,training_sha256=training["value"]["sha256"],receipts={r:dict(claim_sha256=used[r][1],report_sha256=used[r][2]) for r in ROLES[2:]})
    if not path.exists():
        Require(not marker.exists() and not marker.is_symlink(),"interrupted face validation requires owner recovery");WriteOnce(marker,stamp)
    else:
        CheckFile(marker);CheckFile(path);Require(Read(marker)==stamp,"face validation marker changed")
    cases=Cases(plan,scope,frozen,used,ROLES)
    proof=Verify(plan,pin,cases,exposed,claims,training["value"]["frozen"],training["value"]["sha256"])
    Require(proof.get("status")=="p04_calibration_only" and proof.get("hole_occurrence")=="not_established" and proof.get("publication") is False,"face calibration proof differs")
    file_pin=WriteOnce(path,proof)
    return dict(status="p04_calibration_only",proof_path=str(path),proof_sha256=file_pin,hole_occurrence="not_established",capture_authorized=False)


def Run(profile,plan,pin):
    if profile.get("automatic") is not True or profile.get("capture_budget")==0:
        return dict(status="held",reason="face calibration disabled",capture_authorized=False)
    try:
        scope=Scope(profile,plan,pin);Check(profile,plan,pin,scope)
        Require(scope["settings"].get("face_occurrence_calibration_capture_authorized") is True,"face calibration capture not explicitly enabled")
        frozen=Frozen(profile,plan,pin,scope);manifest=scope["output"]/"FaceOccurrenceFrozen.json";ledger=LedgerPath(scope)
        with Locked(scope),closing(sqlite3.connect(scope["store"].as_uri()+"?mode=ro",uri=True,isolation_level=None)) as registry:
            version=registry.execute("PRAGMA data_version").fetchone();exposed=Registry(registry,plan,scope)
            if not ledger.exists():
                Require(not manifest.exists() and not manifest.is_symlink(),"face manifest exists without allowance")
                for prior in scope["claims"].glob("*.json"):
                    Require(prior.resolve(strict=True)==prior,"redirected face claim");CheckFile(prior)
                    Require(b"p04-face-occurrence:" not in prior.read_bytes(),"face calibration claim exists without allowance")
                all_tokens=set().union(*(set(row["tokens"]) for row in plan["cases"]))
                Require(all_tokens.isdisjoint(exposed|Claims(scope)),"face controls already exposed or claimed")
                for request in frozen["requests"].values():
                    path=scope["claims"]/ClaimName(request["case"]);Require(not path.exists() and not path.is_symlink(),"face case claimed")
                WriteOnce(manifest,frozen)
                with closing(sqlite3.connect(ledger.as_uri()+"?mode=rwc",uri=True,timeout=0,isolation_level=None)) as db:
                    db.execute("BEGIN IMMEDIATE")
                    try:
                        db.execute("CREATE TABLE allowance (id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)")
                        db.execute("CREATE TABLE calls (role TEXT PRIMARY KEY, request TEXT NOT NULL, state TEXT NOT NULL, claim TEXT, report TEXT)")
                        db.execute("INSERT INTO allowance VALUES (1,?)",(canonical(frozen),));db.execute("COMMIT")
                    except BaseException:db.execute("ROLLBACK");raise
            CheckFile(manifest);Require(Read(manifest)==frozen,"face frozen manifest changed")
            with closing(sqlite3.connect(ledger.as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)) as db:
                db.execute("BEGIN IMMEDIATE")
                try:
                    used=Rows(db,frozen);own={ClaimName(frozen["requests"][r]["case"]) for r in used};external=Claims(scope,own)
                    reserved=set().union(*(set(row["tokens"]) for row in plan["cases"]))
                    Require(reserved.isdisjoint(exposed|external),"face frozen controls exposed or claimed")
                    charged=[r for r in ROLES if r in used and used[r][0]=="charged"]
                    if charged:
                        Require(len(charged)==1,"multiple interrupted face roles")
                        role=charged[0];seal=Seal(scope,frozen,role)
                        Require(seal is not None,"interrupted face capture requires owner recovery")
                        db.execute("UPDATE calls SET state='complete',claim=?,report=? WHERE role=? AND state='charged'",(seal["claim_sha256"],seal["report_sha256"],role));db.execute("COMMIT")
                        return dict(status="progress",stage="recovered_report",role=role,receipt={k:seal[k] for k in ("claim_sha256","report_sha256")},capture_authorized=False)
                    Check(profile,plan,pin,scope);Require(registry.execute("PRAGMA data_version").fetchone()==version,"face exposure changed")
                    db.execute("COMMIT")
                except BaseException:db.execute("ROLLBACK");raise
        with Locked(scope),closing(sqlite3.connect(ledger.as_uri()+"?mode=ro",uri=True)) as db, \
             closing(sqlite3.connect(scope["store"].as_uri()+"?mode=ro",uri=True,isolation_level=None)) as registry:
            version=registry.execute("PRAGMA data_version").fetchone();Check(profile,plan,pin,scope)
            Require(Rows(db,frozen)==used,"face owner progress changed")
            exposed=Registry(registry,plan,scope);own={ClaimName(frozen["requests"][r]["case"]) for r in used};external=Claims(scope,own)
            Require(all(set(r["tokens"]).isdisjoint(exposed|external) for r in plan["cases"]),"face reservation exposed")
            training=Training(plan,pin,scope,frozen,used,exposed,external) if all(r in used for r in ROLES[:2]) else None
            result=Qualification(plan,pin,scope,frozen,used,exposed,external,training) if all(r in used for r in ROLES) else None
            for r in used:
                if used[r][0]=="complete":Require(Seal(scope,frozen,r,used[r][1],used[r][2]) is not None,"face seal changed during replay")
            Check(profile,plan,pin,scope);Require(Rows(db,frozen)==used and registry.execute("PRAGMA data_version").fetchone()==version,"face evidence changed during replay")
        if result is not None:return result
        Require(len(used)<frozen["budget"],"face calibration allowance exhausted")
        role=ROLES[len(used)];Require(role in ROLES[:2] or training is not None,"face training not frozen")
        with Locked(scope),closing(sqlite3.connect(ledger.as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)) as db,              closing(sqlite3.connect(scope["store"].as_uri()+"?mode=ro",uri=True,isolation_level=None)) as registry:
            db.execute("BEGIN IMMEDIATE")
            try:
                Check(profile,plan,pin,scope);current=Rows(db,frozen);Require(current==used,"face owner progress changed")
                exposed=Registry(registry,plan,scope);own={ClaimName(frozen["requests"][r]["case"]) for r in used};external=Claims(scope,own)
                Require(all(set(r["tokens"]).isdisjoint(exposed|external) for r in plan["cases"]),"face reservation exposed")
                folder=scope["output"]/role;request=frozen["requests"][role];claim_path=scope["claims"]/ClaimName(request["case"])
                Require(not folder.exists() and not folder.is_symlink() and not claim_path.exists() and not claim_path.is_symlink(),"face target already exists")
                db.execute("INSERT INTO calls VALUES (?,?, 'charged',NULL,NULL)",(role,digest(request)));db.execute("COMMIT")
            except BaseException:db.execute("ROLLBACK");raise
        folder.mkdir();Require(folder.resolve(strict=True)==folder,"face capture folder redirected")
        Check(profile,plan,pin,scope);Capture(scope["config"],folder,request);Check(profile,plan,pin,scope)
        seal=Seal(scope,frozen,role);Require(seal is not None,"face capture did not seal")
        with Locked(scope),closing(sqlite3.connect(ledger.as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)) as db,              closing(sqlite3.connect(scope["store"].as_uri()+"?mode=ro",uri=True,isolation_level=None)) as registry:
            db.execute("BEGIN IMMEDIATE")
            try:
                Check(profile,plan,pin,scope);current=Rows(db,frozen);Require(current[role][0]=="charged","face charge changed")
                own={ClaimName(frozen["requests"][r]["case"]) for r in current};external=Claims(scope,own);exposed=Registry(registry,plan,scope)
                Require(all(set(r["tokens"]).isdisjoint(exposed|external) for r in plan["cases"]),"face reservation conflicted during capture")
                changed=db.execute("UPDATE calls SET state='complete',claim=?,report=? WHERE role=? AND state='charged'",(seal["claim_sha256"],seal["report_sha256"],role)).rowcount
                Require(changed==1,"face charge changed");db.execute("COMMIT")
            except BaseException:db.execute("ROLLBACK");raise
        return dict(status="progress",stage="captured",role=role,receipt={k:seal[k] for k in ("claim_sha256","report_sha256")},capture_authorized=False)
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],capture_authorized=False,hole_occurrence="not_established")



def Discover(profile,revision,baseline,snapshot,build,reader):
    if profile is None:return dict(status="absent",capture_authorized=False)
    try:
        Require(isinstance(profile,dict),"invalid face owner profile")
        budget=profile.get("capture_budget");Require(type(budget) is int and 0<=budget<=4,"invalid face budget")
        if budget==0:return dict(status="held",reason="face owner inactive; allowance must not be reset",capture_authorized=False)
        config=Path(profile["config"]).absolute();Read(config,profile["sha256"])
        output=Path(profile["directory"]).absolute();claims=(config.parent/"ProgressCapture").absolute()
        Require(output.resolve(strict=True)==output and claims.resolve(strict=True)==claims,"face owner paths changed")
        manifest=output/"FaceOccurrenceFrozen.json";ledger=output/"FaceOccurrenceOwner.sqlite3"
        Require(not manifest.is_symlink() and not ledger.is_symlink(),"redirected face reservation")
        if not ledger.exists():
            Require(not manifest.exists(),"face manifest exists without allowance")
            for path in claims.glob("*.json"):
                Require(path.resolve(strict=True)==path,"redirected face claim");CheckFile(path)
                Require(b"p04-face-occurrence:" not in path.read_bytes(),"face claim exists without allowance")
            return dict(status="absent",capture_authorized=False)
        CheckFile(ledger);CheckFile(manifest);frozen=Read(manifest);plan=frozen["plan"];pin=frozen["plan_sha256"]
        Require(plan["source_revision"]==revision and plan["baseline"]==baseline and plan["snapshot"]==snapshot
                and plan["build"]==build and plan["reader"]==reader,"face frozen scope differs")
        scope=Scope(profile,plan,pin);Check(profile,plan,pin,scope);Require(Frozen(profile,plan,pin,scope)==frozen and LedgerPath(scope)==ledger,"face frozen owner differs")
        with Locked(scope),closing(sqlite3.connect(ledger.as_uri()+"?mode=ro",uri=True)) as db, \
             closing(sqlite3.connect(scope["store"].as_uri()+"?mode=ro",uri=True,isolation_level=None)) as registry:
            version=registry.execute("PRAGMA data_version").fetchone();used=Rows(db,frozen);exposed=Registry(registry,plan,scope)
            own={ClaimName(frozen["requests"][r]["case"]) for r in used};external=Claims(scope,own)
            Require(all(set(r["tokens"]).isdisjoint(exposed|external) for r in plan["cases"]),"face controls exposed or claimed")
            for role,(state,claim,report) in used.items():
                seal=Seal(scope,frozen,role,claim if state=="complete" else None,report if state=="complete" else None)
                Require(seal is not None,"interrupted face capture requires owner recovery")
            Check(profile,plan,pin,scope);Require(registry.execute("PRAGMA data_version").fetchone()==version,"face exposure changed")
        Require(Read(manifest)==frozen,"face frozen manifest changed")
        return dict(status="resumed",plan=plan,sha256=pin,charged=[r for r in ROLES if r in used],capture_authorized=False)
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],capture_authorized=False)
