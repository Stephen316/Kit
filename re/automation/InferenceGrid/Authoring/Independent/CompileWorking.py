# SPDX-License-Identifier: MIT
"""Compile distinct working-feature experiments against the deployed capture planner."""
import json, sqlite3, subprocess, sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent), str(here.parents[2])]
from PlanChallenges import choose, Candidates, Clean, ROOT, ReadBytes, Require, CheckFrozen, ControlTokens
from ProgressCapture import Guard, PreviouslyPlanned, Worktree, CaseKey
from Records import digest
from RetainedCycle import Pin, Publish


def Compile(spec, requests, db):
    revision = Pin(ROOT)
    Clean(ROOT,revision)
    version = db.execute("pragma data_version").fetchone()
    baseline = spec["baseline"]
    row = db.execute("select payload from frozen where identity=?", (baseline,)).fetchone()
    Require(row is not None, "missing frozen controls")
    record = json.loads(row[0])
    Require(digest(record)==baseline, "changed frozen controls")
    CheckFrozen(record)
    supervisor = Path(record["supervisor"])
    guard = supervisor.parent
    raw = ReadBytes(guard/"Status.json")
    snapshot = sha256(raw).hexdigest()
    Require(snapshot == record["registry"]["snapshot"], "changed capture guard")
    state = json.loads(raw)
    capture = Path(state["source_root"])
    Worktree(capture,state["source_pin"])
    groups, _, _ = Candidates(state,None)
    used, reserved = set(), set()
    for token, owner in db.execute("select token,owner from exposure"):
        used.add(token)
        if owner != "training":
            reserved.add(token)
    registry_tokens=frozenset(used)
    exposed = frozenset(used - reserved)
    def Claims():
        return {p.name:ReadBytes(p) for p in (guard/"ProgressCapture").glob("*.json")}
    initial_claims = Claims()
    claimed = [json.loads(data)["normalized"] for data in initial_claims.values()]
    for case in claimed:
        used.update(ControlTokens(case))
    planned_blind=[]
    planned_cuts=[]
    for cohort in state["cohorts"]:
        plan = ReadBytes(Path(cohort["run"])/"AuthoringPlan.json")
        Require(sha256(plan).hexdigest()==cohort["hashes"]["AuthoringPlan.json"],"changed cohort")
        for sample in json.loads(plan)["samples"].values():
            if sample["application"]=="solidworks":
                used.update(ControlTokens(sample["case"]))
                if sample["case"]["recipe"]=="P04":
                    planned_cuts.append(sample["case"])
                if sample["case"]["recipe"]=="P03":
                    planned_blind.append(sample["case"])
    exclusions=frozenset(used)
    plans = ReadBytes(Path(spec["plans"]))
    Require(sha256(plans).hexdigest()==spec["plans_sha256"],"changed experiment plans")
    allowed = {p["recipe"] for p in json.loads(plans)}
    output = {}
    targets=requests.pop("mass_cache",{})
    if targets:
        from ReplayMass import RunMass
        sys.path.insert(0,str(Path(record["reader"])/"src"))
        mass=output["mass_cache"]=dict(cases=[],status="held")
        try:
            mass.update(status="retained_checks_passed",reason="native cache comparisons passed",
                        **RunMass(groups,targets,spec,revision,snapshot))
        except (ValueError,KeyError,TypeError,OSError,SyntaxError) as exc:
            mass["reason"]=str(exc)[:240]
    from MeasuredTimeline import Align
    inputs=requests.pop("working_timeline",{})
    timelines=Align(inputs,spec,db,record,groups,exposed)
    mirrors={}
    for pin,timeline in timelines.items():
        if timeline.get("recipe")!="mirror-body":
            continue
        try:
            from MirrorWorking import MatchRetained
            mirrors[pin]=MatchRetained(inputs[pin]["path"],pin,Path(spec["store"])/"Exposure.sqlite3",baseline,spec["build"])
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc:
            mirrors[pin]=dict(status="held",reason=str(exc)[:240])
    from TimelineLearning import Learn
    try:
        labels=Learn(inputs,spec,record,groups,exposed,timelines,db)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError) as exc:
        labels=dict(status="held",reason=str(exc)[:240])
    sketch_paths={pin:inputs[pin]["path"] for pin,result in timelines.items()
                  if result.get("recipe") in ("P03","P04") and result.get("status")=="measured_subset" and
                  any(item["measured_type"]=="ProfileFeature" for item in result["matches"].values())}
    sketches={}
    if sketch_paths:
        from MeasuredSketchLengths import ProjectBatch as MeasureSketch
        sketches=MeasureSketch(sketch_paths,Path(spec["store"])/"Exposure.sqlite3",baseline,spec["build"])["results"]
    sketch_transfer={}
    circles={}
    feature_rectangles={}
    radial={}
    holes={}
    if inputs:
        from WorkingSketch import SketchTargets,Transfer,Rectangles
        verified,unverified=SketchTargets(inputs,timelines,spec,snapshot)
        def SelectedTransfer(kind,selector):
            pins={pin for pin,item in inputs.items() if item.get(selector)}
            valid={pin:v for pin,v in verified.items() if pin in pins}
            held={pin:v for pin,v in unverified.items() if pin in pins}
            return Transfer(kind,spec,valid,held) if valid else dict(targets=held)
        holes=SelectedTransfer("hole_profile","hole_owners")
        hole_sources=sorted(pin for pin,item in inputs.items() if item.get("hole_owners"))
        if hole_sources:
            try:
                from HoleTerminationTransfer import Learn as LearnEnds,PrepareValidation,Project as ProjectEnds
                from WorkingHoleDepth import Targets as HoleTargets
                store=Path(spec["store"])/"Exposure.sqlite3"
                from HoleTerminationResume import Discover as DiscoverEnds
                prior=DiscoverEnds(spec.get("hole_termination_owner"),store,hole_sources,revision,baseline,snapshot,spec["build"])
                if prior["status"]=="held":
                    raise ValueError(prior["reason"])
                if prior["status"]=="resumed":
                    training=prior["challenge"]["training"]
                else:
                    training=LearnEnds(store,baseline,spec["build"],reserved)
                rows={pin:dict(source=item["path"],sha256=pin,document=item["document_sha256"],
                               strict=True,hole_owners=item["hole_owners"]) for pin,item in inputs.items() if pin in hole_sources}
                selection=HoleTargets(spec,rows,holes,snapshot,hole_sources)
                transfer=ProjectEnds(store,baseline,spec["build"],training,spec["working_reader"],selection["targets"])
                transfer["targets"].update(selection["held"])
                holes["termination_transfer"]=transfer
                if prior["status"]=="resumed":
                    holes["termination_challenge"]=prior["challenge"]
                else:
                    control=PrepareValidation(training,registry_tokens,exclusions,revision,snapshot)
                    holes["termination_challenge"]=dict(status="prepared",sources=hole_sources,training=training,
                                                        capture_authorized=False,**control)
            except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError) as exc:
                holes["termination_challenge"]=dict(status="held",reason=str(exc)[:240],capture_authorized=False)
            try:
                from HoleDepthChallenge import Prepare as PrepareDepth
                from HoleDepthResume import Discover as DiscoverDepth
                prior=DiscoverDepth(spec.get("hole_depth_owner"),Path(spec["store"])/"Exposure.sqlite3",
                                    hole_sources,revision,baseline,snapshot,spec["build"])
                if prior["status"]=="resumed":
                    holes["depth_challenge"]=prior["challenge"]
                elif prior["status"]=="absent":
                    depth=PrepareDepth(registry_tokens,exclusions,revision,baseline,snapshot,spec["build"])
                    holes["depth_challenge"]=dict(status="prepared",sources=hole_sources,capture_authorized=False,**depth)
                else:
                    holes["depth_challenge"]=prior
            except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc:
                holes["depth_challenge"]=dict(status="held",reason=str(exc)[:240],capture_authorized=False)
            try:
                from HoleSupportChallenge import Prepare
                from HoleSupportResume import Discover
                prior=Discover(spec.get("hole_support_owner"),Path(spec["store"])/"Exposure.sqlite3",
                               hole_sources,revision,baseline,snapshot,spec["build"])
                if prior["status"]=="resumed":
                    holes["support_challenge"]=prior["challenge"]
                elif prior["status"]=="absent":
                    control=Prepare(registry_tokens,exclusions,revision,baseline,snapshot,spec["build"])
                    holes["support_challenge"]=dict(status="prepared",sources=hole_sources,
                        capture_authorized=False,**control)
                else:
                    holes["support_challenge"]=prior
            except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError) as exc:
                holes["support_challenge"]=dict(status="held",reason=str(exc)[:240],capture_authorized=False)
        radial=SelectedTransfer("revolve_rectangle","revolve_owners")
        sketch_transfer=Transfer("length",spec,verified,unverified)
        Rectangles(spec,verified,sketch_transfer)
        feature_rectangles=Transfer("feature_rectangles",spec,verified,unverified)
        circles=Transfer("circle",spec,verified,unverified)
        targets={pin:verified[pin] for pin,r in circles.get("targets",{}).items() if r.get("status")=="provisional"}
        if targets:
            geometry=Transfer("circle_geometry",spec,targets,{})
            circles["geometry"]=geometry
            for pin,result in geometry.get("targets",{}).items():
                if result.get("status")!="provisional":
                    continue
                scalar,=circles["targets"][pin]["fields"]
                if any(result["fields"][key]!=scalar[key] for key in ("owner","parameter")) or result["fields"]["diameter_m"]!=scalar["value"]:
                    geometry["targets"][pin]=dict(status="held",reason="circle owner or diameter mismatch")
    measured_targets=requests.pop("measured_boss",{})
    measured_boss={}
    if measured_targets:
        from AutomaticMeasuredBoss import ProjectBatch
        sys.path.insert(0,str(Path(record["reader"])/"src"))
        measured_boss=ProjectBatch(measured_targets,Path(spec["store"])/"Exposure.sqlite3",baseline,spec["build"])
    cuts=requests.pop("working_cuts",[])
    if cuts:
        from WorkingCut import PlanWorkingCut
        from P04CaptureRequest import BuildP04Request
        try:
            proposal=PlanWorkingCut(spec,cuts,db,revision=revision,state=state,groups=groups,
                                    used=used,claimed=claimed)
            proposal["requests"]=[BuildP04Request(c,snapshot) for c in proposal["cases"]]
            output["P04"]=proposal
            from BindHeldCuts import BindControls, Transitions
            try:
                proposal["parked_discovery"]=BindControls(state,guard,proposal)
                proposal["held_transitions"]=Transitions(Path(spec["p04_replay_cache"])/"Held",
                    guard,snapshot,proposal["parked_discovery"])
            except (ValueError,TypeError,KeyError,OSError) as exc:
                proposal["parked_hold"]=str(exc)[:240]
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            output["P04"]=dict(status="held",reason=str(exc)[:300],cases=[],findings=cuts)
    if cuts or any(item.get("hole_owners") for item in inputs.values()):
        from WorkingFacePlan import Select
        holes["face_calibration"]=Select(spec,revision,snapshot,registry_tokens,exclusions,
            claimed+planned_cuts,output.get("P04",{}).get("cases",[]))
    for recipe, findings in sorted(requests.items()):
        Require(recipe in allowed, "unplanned recipe")
        entry = output[recipe] = dict(findings=findings, cases=[], status="held")
        competing = all(len(f.get("alternatives", [])) > 1 for f in findings)
        if competing:
            Require(recipe.startswith("extrude-"), "unsupported comparison family")
            entry.update(capture_authorized=False, mode="competing_controls")
        row = next((r for g in groups.values() for r in g if r[2]["case"]["recipe"]==recipe),None)
        if row is None:
            entry["reason"]="no verified control"
            continue
        if competing:
            try:
                sys.path.insert(0,str(Path(record["reader"])/"src"))
                from CompareExtrusions import Compare
                entry["comparison"]=Compare(row,findings,spec["build"],exposed)
            except (ValueError, KeyError, TypeError, OSError, ImportError, RuntimeError) as exc:
                entry["comparison"]=dict(status="held",reason=str(exc)[:240])
        try:
            if recipe=="revolve-midplane" and "midplane_owner" in spec:
                from WorkingMidplane import MidplaneTrial
                from ProgressCapture import Read
                sys.path.insert(0,str(Path(record["reader"])/"src"))
                Guard(supervisor,snapshot,row[2]["feature"],recipe)
                profile=spec["midplane_owner"]
                folder=Path(profile["directory"])
                proof=folder/"Qualified.json"
                trial=MidplaneTrial(groups,findings,spec["build"],Read(proof) if proof.exists() else None)
                if (folder/"Frozen.json").exists() or not profile.get("capture_budget"):
                    entry.update(status="reserved",reason="checking sweep reservation",inference=trial)
                    continue
            profile=spec.get("radius_owner") if recipe=="fillet-constant" else None
            if recipe=="fillet-constant":
                from WorkingRadius import RadiusTrial
                from ProgressCapture import Read
                sys.path.insert(0,str(Path(record["reader"])/"src"))
                Guard(supervisor,snapshot,row[2]["feature"],recipe)
                frozen=profile and (Path(profile["directory"])/"Frozen.json").exists()
                proof=Path(profile["directory"])/"Qualified.json" if frozen else None
                trial=RadiusTrial(groups,findings,spec["build"],Read(proof) if proof and proof.exists() else None)
                if frozen or (profile and profile.get("automatic") is True):
                    from RadiusReservation import Reservations
                    pins=dict(snapshot=snapshot,baseline=baseline,rule=trial["rule"],
                              config=profile["sha256"],plans=spec["plans_sha256"])
                    if frozen or Reservations(Path(profile["config"]),pins) or not profile.get("capture_budget"):
                        entry.update(status="reserved",reason="checking radius reservation",inference=trial)
                        continue
            cases = choose(row,used)
            Require(cases,"no fresh control")
            for candidate in cases:
                case = candidate["selection"]["case"]
                PreviouslyPlanned(state,case)
                Require(all(CaseKey(case)!=CaseKey(c) for c in claimed),"claimed case")
            hashes = json.loads(subprocess.check_output([sys.executable,"-I","-B",here/"ReplayChallenges.py"],
                cwd=capture,input=json.dumps(dict(revision=state["source_pin"],cases=cases)).encode(),timeout=120))
            for candidate, pin in zip(cases,hashes,strict=True):
                candidate["capture_plan_digest"]=pin
            entry["cases"]=cases
            Guard(supervisor,snapshot,row[2]["feature"],recipe)
            if recipe == "fillet-constant" or (recipe=="revolve-midplane" and "midplane_owner" in spec):
                entry["inference"]=trial
            if competing:
                entry.update(status="comparison_only",reason="ambiguous extrusion requires distinguishing evidence")
            elif any(f.get("comparison_only") for f in findings):
                entry.update(status="comparison_only",capture_authorized=False,
                             reason="typed family controls require independent operation evidence")
            else:
                entry.update(status="prepared",reason="native owner admission required")
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
            entry["reason"]=str(error)[:300]
    extrusions={}
    comparisons={k:v for k,v in output.items() if v.get("mode")=="competing_controls"}
    if comparisons:
        from ExtrusionDimensions import Fit, Challenge, Project, Shared, ChallengeWorking
        training={k:v.get("comparison",{}).get("observations",[]) for k,v in comparisons.items()}
        from BlindExtrusionControls import Discover
        findings=[f for entry in comparisons.values() for f in entry["findings"]]
        blind_rows=[r for g in groups.values() for r in g if r[2]["case"]["recipe"]=="P03"]
        blind=Discover({"blind":blind_rows[:3]},findings,spec["build"],exposed)
        models=Fit(training)
        tests={}
        paths={}
        used_tokens={t for v in comparisons.values() for t in v.get("comparison",{}).get("tokens",[])}
        used_tokens.update(t for m in blind["matches"] for t in m["tokens"])
        for recipe,entry in comparisons.items():
            tests[recipe]=[]
            for f in entry["findings"]:
                paths[f["source"]]=f["working_path"]
            roster=[r for g in groups.values() for r in g if r[2]["case"]["recipe"]==recipe]
            for other in roster[1:5]:
                try:
                    check=Compare(other,entry["findings"],spec["build"],exposed)
                    if used_tokens.isdisjoint(check["tokens"]):
                        used_tokens.update(check["tokens"])
                        tests[recipe]=check["observations"]
                        break
                    entry["challenge_hold"]="overlapping evidence"
                except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError) as exc:
                    entry["challenge_hold"]=str(exc)[:180]
            if tests[recipe]:
                entry.pop("challenge_hold",None)
        Challenge(models,tests)
        from ExtrusionCounterexamples import SelectCounterexamples, TokenDigest
        from ReplayRetained import SourceKey
        followups={}
        for recipe in comparisons:
            roster=[r for g in groups.values() for r in g if r[2]["case"]["recipe"]==recipe]
            if len(roster)>5:
                followups[recipe]=roster[5]
        reserved_sources={"source:"+digest(list(SourceKey(r))) for r in followups.values()}
        options=dict(excluded_tokens=used_tokens|reserved_sources)
        selector=SelectCounterexamples
        if spec.get("extrusion_intents"):
            from ExtrusionCounterexampleCache import CachedSelectCounterexamples
            selector=CachedSelectCounterexamples
            cache=Path(spec["extrusion_intents"])
            Require(cache.is_absolute() and cache.resolve()==cache,"redirected extrusion rules")
            cache.parent.mkdir(parents=True,exist_ok=True)
            options.update(directory=cache,revision=revision,snapshot=snapshot,
                           reader_revision=spec["working_reader"]["revision"])
        report=selector(groups,comparisons,models,spec["build"],exposed,**options)
        refined=report.pop("training")
        if report["progress"]:
            report["initial_models"]=models
            report["initial_tests"]=tests
            used_tokens.update(report["examined_tokens"])
            training=refined
            models=Fit(training)
            tests={k:[] for k in comparisons}
            for recipe,other in followups.items():
                try:
                    check=Compare(other,findings,spec["build"],exposed)
                    Require(used_tokens.isdisjoint(check["tokens"]),"consumed follow-up evidence")
                    tests[recipe]=check["observations"]
                    used_tokens.update(check["tokens"])
                except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError) as exc:
                    comparisons[recipe]["challenge_hold"]=str(exc)[:180]
            Challenge(models,tests)
            for model in models:
                for prior_model in report["initial_models"]:
                    if prior_model["counterexamples"] and all(model[k]==prior_model[k] for k in ("recipe","shape","fields")):
                        model.update(status="held",prior_failures=prior_model["counterexamples"])
        shared=Shared(models,training,tests)
        targets={}
        for pin,path in paths.items():
            try:
                targets[pin]=Project(path,pin,models,shared)
            except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError) as exc:
                targets[pin]=[dict(status="held",reason=str(exc)[:180])]
        rejected=ChallengeWorking(models,targets,timelines,inputs,spec)
        if rejected:
            shared=Shared(models,training,tests)
            for items in targets.values():
                for item in items:
                    if item.get("candidate") in rejected:
                        item["reason"]="working measurement contradicted dimension mapping"
                    if "shared_candidates" in item:
                        del item["shared_candidates"]
                        item["reason"]="shared dimension mapping requires replay after counterexample"
        blind_evidence=digest(blind)
        shapes=[v["shape"] for items in targets.values() for v in items
                if v.get("shape")==[320,0,0,["D1"]]]
        if shapes:
            from BlindControlFreeze import FreezePair
            try:
                base=next(r for r in blind_rows if json.loads(ReadBytes(r[0]/"AuthoringPlan.json"))["mode"]=="discovery")
                folder=Path(spec["extrusion_intents"])/"Blind"
                Require(folder.resolve()==folder,"redirected blind reservation")
                folder.mkdir(exist_ok=True)
                name=digest([revision,snapshot,spec["build"],shapes[0],TokenDigest(used),digest(base[2])])
                blind_profile=spec.get("blind_owner",{"capture_budget":0})
                frozen_path=folder/(name+".json")
                recovery={"status":"absent"}
                if blind_profile["capture_budget"] or "directory" in blind_profile:
                    from BlindRestart import Discover as DiscoverBlind
                    recovery=DiscoverBlind(blind_profile,snapshot,base)
                    Require(not recovery.get("interrupted"),"interrupted blind control requires owner recovery")
                    if blind_profile["capture_budget"] or recovery["status"]!="absent":
                        frozen_path=Path(blind_profile["directory"]).absolute()/"Frozen.json"
                if recovery["status"]=="absent":
                    record_pair=FreezePair(base,shapes[0],used,claimed+planned_blind,revision,spec["build"],frozen_path)
                    from BlindCaptureRequests import Prepare
                    requests_blind=Prepare(record_pair,record_pair["freeze_sha256"],snapshot,
                                           blind_profile["capture_budget"])
                else:
                    record_pair=json.loads(ReadBytes(frozen_path))
                    Require(record_pair["shape"]==shapes[0] and record_pair["build"]==spec["build"],
                            "different frozen blind owner scope")
                    requests_blind=recovery["prepared"]
                    Require(requests_blind["freeze"]==record_pair["freeze_sha256"],"blind freeze changed")
                blind["next_pair"]=dict(owner_requests=requests_blind,cases=record_pair["roles"]["training"],revision=record_pair["revision"],
                    validation=record_pair["roles"]["validation"],status="prepared",capture_authorized=False,
                    path=str(frozen_path),sha256=sha256(ReadBytes(frozen_path)).hexdigest())
            except (StopIteration,ValueError,TypeError,KeyError,OSError,sqlite3.Error,subprocess.SubprocessError) as exc:
                blind["next_pair"]=dict(status="held",reason=str(exc)[:240] or "no discovery row")
        extrusions=dict(counterexamples=report,blind=blind,shared=shared,models=models,tests=tests,targets=targets,build=spec["build"],publication=False)
    CheckFrozen(record)
    Worktree(capture,state["source_pin"])
    Clean(ROOT,revision)
    Require(Claims()==initial_claims and ReadBytes(guard/"Status.json")==raw and
            db.execute("pragma data_version").fetchone()==version,"evidence changed during planning")
    batch=dict(revision=revision,baseline=baseline,snapshot=snapshot,capture_revision=state["source_pin"],capture_root=str(capture),
                plans_sha256=spec["plans_sha256"],extrusions=extrusions,experiments=output,timelines=timelines,mirrors=mirrors,timeline_learning=labels,sketch_lengths=sketches,sketch_transfer=sketch_transfer,circle_transfer=circles,feature_rectangles=feature_rectangles,revolve_rectangles=radial,hole_profiles=holes,measured_boss=measured_boss,capture_authorized=False)
    if comparisons and spec.get("extrusion_intents"):
        from FreezeExtrusion import Freeze
        directory=Path(spec["extrusion_intents"])
        Require(directory.is_absolute() and directory.resolve()==directory,"redirected extrusion rules")
        directory.mkdir(parents=True,exist_ok=True)
        intents=extrusions["intents"]={}
        pins=dict(registry_exposure=TokenDigest(registry_tokens),reader=digest(record["reader"]), evidence=digest(extrusions["tests"]),
                  training=digest(training), blind=blind_evidence, inputs=digest(sorted(paths)),guard=snapshot,
                  reader_revision=digest(spec["working_reader"]))
        scope=dict(pins=pins,baseline=baseline,plans=spec["plans_sha256"],
                   build=spec["build"],exclusions=TokenDigest(exclusions))
        for model in models:
            if model["status"]!="retained_candidate":
                continue
            recipe=model["recipe"]
            try:
                from ExtrusionReservations import ExtrusionReservations
                with closing(ExtrusionReservations(directory/"Reservations.sqlite3",
                             Path(spec["store"])/"Exposure.sqlite3")) as ledger:
                    profile=spec.get("extrusion_owner")
                    if profile:
                        from DiscoverExtrusion import Discover
                        found=Discover(directory,Path(spec["store"])/"Exposure.sqlite3",profile["config"],
                                       profile["sha256"],model,state["source_pin"],snapshot,spec["working_reader"])
                        if found:
                            frozen_path=Path(found["intent_path"])
                            frozen=json.loads(ReadBytes(frozen_path))
                            Require(sha256(ReadBytes(frozen_path)).hexdigest()==found["intent_sha256"],
                                    "recovered reservation digest changed")
                            Require(frozen["pins"]["baseline"]==baseline and frozen["pins"]["build"]==spec["build"]
                                    and frozen["pins"]["plans_sha256"]==spec["plans_sha256"]
                                    and all(frozen["source_pins"][k]==pins[k] for k in pins if k!="inputs"),
                                    "different recovered validation evidence")
                            frozen_tokens={token for item in frozen["cases"] for token in item["tokens"]}
                            if found["status"]=="reserved_inactive":
                                Require(frozen_tokens.isdisjoint(exclusions)
                                        and set(frozen["exclusion_tokens"])==exclusions
                                        and output[recipe]["cases"]==frozen["cases"],
                                        "inactive controls or exposure changed")
                            Require(all(sha256(ReadBytes(Path(file))).hexdigest()==source
                                        for source,file in paths.items()),"working inputs changed during recovery")
                            output[recipe]["cases"]=frozen["cases"]
                            claim=ledger.reserve(frozen_path,found["intent_sha256"])
                            intents[recipe]=dict(claim,path=str(frozen_path),sha256=found["intent_sha256"],
                                frozen_revision=frozen["pins"]["revision"],resumed=True,owner_cases=found["cases"],
                                original_inputs=frozen["source_pins"]["inputs"],current_inputs=pins["inputs"])
                            continue
                    cases=output[recipe]["cases"]
                    existing=ledger.prior_revision(cases)
                    frozen_revision=existing[0] if existing else revision
                    key=digest(dict(scope,revision=frozen_revision))
                    path=directory/(digest([key,model,cases])+".json")
                    if existing:
                        Require(path.is_file() and sha256(ReadBytes(path)).hexdigest()==existing[1],
                                "reserved validation belongs to another evidence set")
                    receipt=Freeze(path,dict(batch,revision=frozen_revision),recipe,exclusions,pins,resume=True)
                    Require(sha256(ReadBytes(path)).hexdigest()==receipt["sha256"],"changed extrusion intent")
                    claim=ledger.reserve(path,receipt["sha256"])
                    receipt["frozen_revision"]=frozen_revision
                intents[recipe]=dict(receipt,**claim)
            except (ValueError,TypeError,KeyError,OSError,sqlite3.Error) as exc:
                intents[recipe]=dict(status="held",reason=str(exc)[:240])
        Require(Claims()==initial_claims and ReadBytes(guard/"Status.json")==raw and
                db.execute("pragma data_version").fetchone()==version,"exposure changed during freeze")
    return batch


if __name__=="__main__":
    spec, requests = json.load(sys.stdin)
    path=Path(spec["store"]).resolve(strict=True)/"Exposure.sqlite3"
    Require(path.resolve(strict=True)==path,"redirected evidence store")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        batch=Compile(spec,requests,db)
    cut=batch["experiments"].get("P04",{})
    if spec.get("cut_owner") and cut.get("contract")=="conditional-cut":
        try:
            from WorkingReports import CutProfile
            profile=CutProfile(spec["cut_owner"],cut,spec.get("working_documents",{}))
            result=subprocess.run([sys.executable,"-I","-B",here/"RunCutPair.py"],
                input=json.dumps([profile,cut,str(path),spec["build"]]).encode(),
                capture_output=True,timeout=420)
            Require(result.returncode==0,result.stderr.decode(errors="replace")[-400:])
            cut["validation"]=json.loads(result.stdout)
        except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as exc:
            cut["validation_hold"]=str(exc)[:400]
    if spec.get("extrusion_owner") and batch["extrusions"].get("intents"):
        try:
            subset={k:spec[k] for k in ("working_reader","extrusion_owner","extrusion_intents")}
            subset["blind_owner"]=spec.get("blind_owner",{"capture_budget":0})
            subset["baseline"]=spec["baseline"]
            subset["blind_source_evidence"]=spec.get("blind_source_evidence",[])
            task={k:batch[k] for k in ("extrusions","capture_root","experiments")}
            task["experiments"]={k:{"findings":v["findings"]} for k,v in batch["experiments"].items()
                                 if v.get("mode")=="competing_controls"}
            result=subprocess.run([sys.executable,"-I","-B",here/"RunExtrusionPairs.py"],
                  input=json.dumps([subset,task,str(path)]).encode(),capture_output=True,timeout=420)
            Require(result.returncode==0,result.stderr.decode(errors="replace")[-400:])
            batch["extrusions"]=json.loads(result.stdout)
        except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as exc:
            batch["extrusions"]["validation_hold"]=str(exc)[:400]
    sweep=batch["experiments"].get("revolve-midplane",{})
    if "midplane_owner" in spec and "inference" in sweep:
        from QualifyRadius import Qualify
        try:
            profile=spec["midplane_owner"]
            Require(profile.get("automatic") is True,"automatic sweep profile required")
            if profile.get("capture_budget")==2:
                batch["capture_authorized"]="reserved sweep pair only"
            Qualify(profile,batch,sweep,"revolve-midplane")
            if sweep["status"]=="qualified_field":
                from CompareSweeps import CompareSweeps
                CompareSweeps(profile,batch,sweep)
        except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as exc:
            sweep.update(status="held",reason=str(exc)[-500:])
    entry=batch["experiments"].get("fillet-constant",{})
    if "radius_owner" in spec and "inference" in entry:
        from QualifyRadius import Qualify
        try:
            profile=spec["radius_owner"]
            if profile.get("capture_budget",0 if profile.get("automatic") is True else 2)==2:
                batch["capture_authorized"]="reserved radius pair only"
            Qualify(spec["radius_owner"],batch,entry)
            if entry["status"]!="qualified_field":
                print(json.dumps(batch))
                sys.exit(0)
            from WorkingRadius import ProjectWorking
            ProjectWorking(entry)
            if "comparison" in spec["radius_owner"]:
                from CompareWorkingRadius import CompareWorking
                CompareWorking(entry,spec["radius_owner"]["comparison"])
            else:
                from SelectComparisons import SelectComparisons
                SelectComparisons(spec["radius_owner"],batch,entry)
        except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as exc:
            entry.update(status="held",reason=str(exc)[-500:])
    print(json.dumps(batch))
