# SPDX-License-Identifier: MIT
"""Compile one explicit discriminator per validation gap for offline owner review."""
import argparse,json,sqlite3,sys,subprocess
from contextlib import closing
from pathlib import Path
from hashlib import sha256
from QualifiedRead import Candidates,CaseEvidence,CheckFrozen,Clean,LoadProof,ReadBytes,Require,ROOT,digest
from CaseEvidence import CaseToken, ControlTokens
from ConditionalChallenge import CutTokens, conditional
from ProgressCapture import Guard,PreviouslyPlanned,CaseKey,Worktree

def observed(case,slots,record):
    values={}
    missing=[]
    for slot in slots:
        for name in record["fields"][slot]:
            field,_,owner=name.partition("@")
            if field in ("depth_mm","cut_depth_mm"):field="depth_m"
            readings=set()
            for s in case["samples"]:
                matches=[f for f in s["native"]["feature_tree"] if f["name"]==(owner or "RecipeFeature")]
                if len(matches)!=1 or matches[0]["suppressed"] or field not in (matches[0].get("operation") or {}):
                    missing.append(dict(field=name,source=s["source"],reason="missing active native owner"))
                    continue
                feature=matches[0]
                readings.add(feature["operation"][field])
            Require(len(readings)>=2,"control lacks required variation: "+name)
            values[name]=sorted(readings)
    return values,missing

def ChallengeTokens(case):
    return CutTokens(case) if case["recipe"]=="P04" else ControlTokens(case)


def choose(row,used,cut=False):
    from InferenceGrid.Authoring.ReadCases import MakeCase
    from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
    from CaptureTools.Catalogue.Recipes.RecipeEdits import RecipeEdits
    item=row[2]
    base=item["case"]
    recipe=base["recipe"]
    options={k:v for k,v in base["options"].items() if k!="program"}
    mode=json.loads(ReadBytes(row[0]/"AuthoringPlan.json"))["mode"]
    cases=[]
    if not any(k in base["parameters"] for k in ("width_mm","length_mm","diameter_mm")):
        if cut or not base["parameters"] or recipe not in KRecipeBuilders:
            return []
        from RefillCandidates import RefillCandidates
        entry = dict(selection=item, feature=item["feature"])
        for candidate in RefillCandidates(entry, mode, digest(base)):
            tokens = candidate["tokens"]
            if candidate["selection"]["case"]["recipe"] != recipe or not used.isdisjoint(tokens):
                continue
            used.update(tokens)
            cases.append(dict(mode=mode, **{k:candidate[k] for k in ("identity","override","selection","tokens")}))
            if len(cases)==2:
                break
        return cases
    for i in range(1,33):
        params={k:round(v*4)/4 for k,v in base["parameters"].items()}
        key=next(k for k in ("width_mm","length_mm","diameter_mm") if k in params)
        params[key]=round(params[key])+i/8
        if cut:
            params["cut_depth_mm"]=params["depth_mm"]*(8+i)/64
        override=dict(application="solidworks",feature=item["feature"],options=options,parameters=params)
        try:
            selection=MakeCase("solidworks",item["feature"],override,mode,Required=True)
            case=selection["case"]
            Require(case["recipe"]==recipe,"recipe alias")
            tokens=ChallengeTokens(case)
            if recipe in KRecipeBuilders:
                edits=RecipeEdits({k:v for k,v in case.items() if k!="id"},KRecipeBuilders[recipe])
                for edit in edits:
                    tokens.add(CaseToken(dict(recipe=recipe,parameters=edit["parameters"],options=options)))
        except ValueError:
            continue
        if not used.isdisjoint(tokens):continue
        used.update(tokens)
        cases.append(dict(identity="solidworks:"+case["id"],mode=mode,override=override,selection=selection,tokens=sorted(tokens)))
        if len(cases)==2:break
    return cases

def run(args,db):
    raw=ReadBytes(args.validation)
    Require(sha256(raw).hexdigest()==args.validation_sha256,"changed validation")
    report=json.loads(raw)
    baseline=report["baseline"]
    slots=sorted(report["held"])
    Require(slots,"no held rules")
    record=LoadProof(db,baseline,slots[0])
    CheckFrozen(record)
    sys.path.insert(0,str(Path(record["reader"])/"src"))
    supervisor=Path(record["supervisor"])
    guard=supervisor.parent
    frozen=ReadBytes(guard/"Status.json")
    state=json.loads(frozen)
    snapshot=sha256(frozen).hexdigest()
    Require(snapshot==record["registry"]["snapshot"],"changed guard")
    capture=Path(state["source_root"])
    Worktree(capture,state["source_pin"])
    groups,_,pins=Candidates(state,None)
    used={r[0] for r in db.execute("SELECT DISTINCT token FROM exposure")}
    claims=guard/"ProgressCapture"
    def reserved():
        return {p.name:ReadBytes(p) for p in claims.glob("*.json")}
    prior=reserved()
    claimed=[json.loads(b)["normalized"] for b in prior.values()]
    used.update(token for c in claimed for token in ChallengeTokens(c))
    for entry in state["cohorts"]:
        plan=ReadBytes(Path(entry["run"])/"AuthoringPlan.json")
        Require(sha256(plan).hexdigest()==entry["hashes"]["AuthoringPlan.json"],"changed cohort")
        used.update(token for s in json.loads(plan)["samples"].values() if s["application"]=="solidworks" for token in ChallengeTokens(s["case"]))
    recipes={}
    for slot in slots:
        gap=report["held"][slot]
        Require(LoadProof(db,baseline,slot)==record and not gap["failures"] and not gap["compared"]
            and gap["required_cases"]==2 and gap["reason"]=="new disjoint native validation cases required","unsupported gap")
        recipes.setdefault(slot.removeprefix("switch/"),[]).append(slot)
    proposals={}
    conditional_proposals={}
    for recipe,targets in recipes.items():
        row=next(r for group in groups.values() for r in group if r[2]["case"]["recipe"]==recipe)
        control=CaseEvidence(row)
        values,missing=observed(control,targets,record)
        alternate=None
        conditional_hold = None
        if recipe=="P04" and targets==["P04"] and missing:
            try:
                alternate=conditional(args,db,baseline,record,control,missing)
            except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
                if args.conditional_cut:
                    raise
                conditional_hold = str(error)[:240]
        cases=[] if missing and not alternate else choose(row,used,cut=bool(alternate))
        feature=row[2]["feature"]
        try:
            Guard(supervisor,snapshot,feature,recipe)
            reason="explicit owner decision required"
        except ValueError as exc:
            reason=str(exc)
        if not cases and (not missing or alternate):
            reason="no disjoint executable control available"
        elif conditional_hold:
            reason=conditional_hold
        for candidate in cases:
            case=candidate["selection"]["case"]
            PreviouslyPlanned(state,case)
            Require(all(CaseKey(case)!=CaseKey(c) for c in claimed),"claimed case")
        proposals[recipe]=dict(slots=targets,feature=feature,control=control["source"],observed=values,missing=missing,
            cases=cases,reason=reason,stop="one explicit case only, re-evaluate after return or refusal")
        if alternate:
            proposals[recipe]["cases"]=[]
            conditional_proposals[recipe]=dict(alternate,feature=feature,cases=cases,reason=reason,
                stop="one explicit case only, re-evaluate after return or refusal")
        print(recipe,len(cases),reason,flush=True)
    cases=[c for p in (*proposals.values(),*conditional_proposals.values()) for c in p["cases"]]
    helper=Path(__file__).resolve().with_name("ReplayChallenges.py")
    hashes=json.loads(subprocess.check_output([sys.executable,"-I","-B",helper],cwd=capture,
        input=json.dumps(dict(revision=state["source_pin"],cases=cases)).encode()))
    for item,h in zip(cases,hashes,strict=True):item["capture_plan_digest"]=h
    Worktree(capture,state["source_pin"])
    CheckFrozen(record)
    Clean(ROOT,args.revision)
    Require(prior==reserved() and raw==ReadBytes(args.validation) and frozen==ReadBytes(guard/"Status.json")
        and pins==Candidates(state,None)[2]
        and db.execute("pragma data_version").fetchone()==args.version,"changed evidence")
    result=dict(baseline=baseline,validation=args.validation_sha256,revision=args.revision,capture_revision=state["source_pin"],
        snapshot=snapshot,proposals=proposals,capture_authorized=False,native_acceptance="not_established")
    if args.conditional_cut:
        Require("P04" in conditional_proposals,"no conditional cut gap")
    if conditional_proposals:
        result["conditional_proposals"]=conditional_proposals
    with args.output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,sort_keys=True)
    return 3

if __name__=="__main__":
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for name in ("store","validation","output"):parser.add_argument("--"+name,type=Path,required=True)
    for name in ("validation-sha256","revision"):parser.add_argument("--"+name,required=True)
    parser.add_argument("--conditional-cut",action="store_true")
    args=parser.parse_args()
    Clean(ROOT,args.revision)
    path=args.store.resolve(strict=True)/"Exposure.sqlite3"
    Require(path.resolve(strict=True)==path and not args.output.exists(),"invalid store or occupied output")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        args.version=db.execute("pragma data_version").fetchone()
        sys.exit(run(args,db))
