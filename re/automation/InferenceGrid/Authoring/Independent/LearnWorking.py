# SPDX-License-Identifier: MIT
"""Learn missing scalar bindings on demand using the independent evidence store."""
import json, sqlite3, sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent), str(here.parents[2])]
from QualifiedRead import LoadProof, CheckFrozen, ReadBytes, Candidates, Require, digest, CheckOwners, BatchProjector
from MeasuredSource import FrozenSource, ConfirmSource
from CaseEvidence import CaseEvidence
from ExtendFields import Learn, Decode
from functools import partial
from ReplayWorking import Replay
from WorkingOwner import WorkingMove
from LearnAngles import LearnAngles, ProjectAngles
from SelectQualified import Shape, Training
from RetainedCycle import Publish, Clean, ROOT, Pin


def Batch(spec, inputs, home):
    Require(inputs and len(inputs)==len({pin for source,pin in inputs}),"duplicate batch source")
    validation=Path(spec["validation"])
    baseline=spec["baseline"]
    revision = Pin(ROOT)
    Clean(ROOT, revision)
    proof = ReadBytes(validation)
    Require(sha256(proof).hexdigest()==spec["validation_sha256"], "changed validation")
    report = json.loads(proof)
    Require(report["baseline"]==baseline, "different learning baseline")
    path = Path(spec["store"]).resolve(strict=True) / "Exposure.sqlite3"
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True, isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone()
        slots = [k for k,v in report["qualified"].items() if v["worker"] in ("learning","diameter","collision")]
        Require(slots, "no independent scalar evidence")
        record = LoadProof(db,baseline,slots[0])
        settings = CheckFrozen(record)
        sys.path.insert(0,str(Path(record["reader"])/"src"))
        guard = Path(record["supervisor"]).parent/"Status.json"
        frozen=ReadBytes(guard)
        Require(sha256(frozen).hexdigest()==record["pins"][str(guard.resolve())],"training roster changed")
        groups,_,_ = Candidates(json.loads(frozen),None)
        routes={}
        build=spec["build"]
        for slot in slots:
            signatures,_=Training(db,record,groups,slot,build)
            for shape in signatures:
                routes.setdefault(shape,[]).append(slot)
        project=BatchProjector()
        results={}
        for path,pin in inputs:
            source=Path(path)
            args=SimpleNamespace(source=source,baseline=baseline,validation=validation)
            try:
                raw=ReadBytes(source)
                Require(sha256(raw).hexdigest()==pin,"working input changed")
                shape=Shape(raw)
                matches=routes.get(shape,[])
                result=One(spec,source,pin,home,args,db,proof,revision,record,settings,groups,shape,matches,build,raw,report,project)
                if result.get("status")=="held":
                    results[pin]=dict(held=result["reason"],proposal=result)
                else:
                    results[pin]=dict(projection=result)
            except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError,sqlite3.Error) as exc:
                results[pin]=dict(held=str(exc)[:500] or type(exc).__name__)
        Clean(ROOT,revision)
        CheckFrozen(record)
        Require(ReadBytes(guard)==frozen and ReadBytes(validation)==proof and
                db.execute("PRAGMA data_version").fetchone()==version,"learning evidence changed during batch")
        return results


def Apply(spec,source,pin,home):
    row=Batch(spec,[(source,pin)],home)[pin]
    Require("projection" in row,row.get("held","learning failed"))
    return row["projection"]


def One(spec,source,pin,home,args,db,proof,revision,record,settings,groups,shape,matches,build,raw,report,project):
    Require(len(matches)==1, "no unique scalar training route")
    slot = args.slot = matches[0]
    item = LoadProof(db,args.baseline,slot)["registry"]["rules"][slot]
    worker = item["worker"]
    Require(slot in {"learning":("move-body","scale-body"),"diameter":("hole-simple",),
                     "collision":("revolve-two-direction",)}[worker], "unsupported learner")
    angles = worker == "collision"
    decode = ProjectAngles if angles else partial(Decode, working_move=WorkingMove)
    folder = home / digest([args.baseline, revision, slot, spec["validation_sha256"]])
    folder.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(folder/"Owner.sqlite3",timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        cache = folder/"Rule.json"
        if cache.exists():
            rule = json.loads(ReadBytes(cache))
            state = "reused"
        else:
            rows = [r for g in groups.values() for r in g if r[2]["case"]["recipe"]==slot][:6]
            cases = []
            for row in rows:
                case = CaseEvidence(row)
                cases.append(case)
                CheckOwners(db,worker,[("training",case["tokens"])])
            result = LearnAngles(cases,settings,slot,item,build) if angles else Learn(slot,rows,folder)
            Require(result["status"]=="active",result.get("reason","insufficient controls"))
            rule = result["rule"]
            state = "learned"
        Require(digest(rule)==item["rule"] and (rule["plan"] if angles else rule)["build"]==build, "candidate needs fresh independent evidence")
        trials = Replay(record,slot,db,rule,build,decode)
        if trials:
            Publish(folder/"Experiments.json", dict(rule=item["rule"], results=trials, exposure="training"))
        matches = [(case, file) for case in report["qualified"][slot]["evidence"]
                   for file in case["files"] if file["source"] == pin]
        if matches:
            Require(len(matches)==1, "ambiguous validation source")
            case, file = matches[0]
            args.build = build
            # Project reopens each checkpoint, verifies ownership and checks the measured build.
            projection = project(args,db)
            Require(projection["fields"] == file["fields"], "different validation projection")
            projection["measured_source"] = dict(checkpoint=file["checkpoint"],source=case["source"],
                native=file["native"],build=build,archive=pin,fields=sorted(projection["fields"]),
                exposure="validation_replay")
        elif pin in trials:
            trial = trials[pin]
            args.build = trial["build"]
            projection = project(args,db)
            Require(projection["fields"] == trial["fields"], "different experiment projection")
            projection["measured_source"] = dict(trial, fields=sorted(trial["fields"]),
                                                 exposure="training_experiment")
        elif db.execute("SELECT 1 FROM exposure WHERE worker=? AND token=? AND owner='training'",
                        (item["worker"],"archive:"+pin)).fetchone():
            retained = FrozenSource(args,db)
            args.build = retained[-1]["build"]
            projection = project(args,db)
            ConfirmSource(args,db,retained,projection)
        else:
            candidate = decode(rule, raw, build)
            Require(ReadBytes(args.validation)==proof and ReadBytes(source)==raw,"changed proposal evidence")
            Require(sorted(candidate)==record["fields"][slot],"partial candidate roster")
            proposal=dict(source=pin,slot=slot,rule=item["rule"],runner_revision=revision,baseline=args.baseline,
                          validation_sha256=spec["validation_sha256"],assumed_build=build,fields=candidate,
                          status="held",reason="independent build identity required",publication=False,
                          registry_admission=False,native_acceptance="not_established")
            Publish(folder/(pin+".proposal.json"),proposal)
            return proposal
        Require(decode(rule,raw,args.build)==projection["fields"],"learned and registered fields differ")
        Require(ReadBytes(args.validation)==proof and ReadBytes(source)==raw,"changed evidence")
        if not cache.exists():
            Publish(cache,rule)
        return dict(projection, learning=state, shape=shape, experiment_saves=len(trials))


if __name__=="__main__":
    if sys.argv[1:]==["--batch"]:
        spec,inputs,home=json.load(sys.stdin)
        print(json.dumps(Batch(spec,inputs,Path(home)),allow_nan=False))
        sys.exit(0)
    spec,source,pin,home,target=sys.argv[1:]
    Publish(Path(target), Apply(json.loads(spec),Path(source),pin,Path(home)))
