# SPDX-License-Identifier: MIT
"""Expand a pinned supervised field roster over its complete retained training set."""
import argparse,base64,json,sqlite3,subprocess,sys
from contextlib import closing,ExitStack
from hashlib import sha256
from pathlib import Path
from QualifiedRead import Candidates,CaseEvidence,CheckFrozen,CheckOwners,Clean,LoadProof,ReadBytes,Require,ROOT,SourceKey,digest
from CaseEvidence import CompareNative,CaseToken
from SelectQualified import Shape,Training

def pinned(path,expected):
    raw=ReadBytes(path)
    Require(sha256(raw).hexdigest()==expected,"changed "+str(path))
    return json.loads(raw)

def stop(p):
    p.stdin.close()
    try:
        p.wait(timeout=15)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    p.stdout.close()
    Require(p.returncode==0,"worker failed")

def projectors(stack,root,sdk,worker,rule):
    processes=[]
    for _ in range(2):
        child=subprocess.Popen([sys.executable,"-I","-B",Path(__file__).with_name("FieldStream.py").resolve(),sdk,worker],
            cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8")
        stack.callback(stop,child)
        child.stdin.write(json.dumps(rule)+"\n")
        processes.append(child)
    def project(s):
        line=json.dumps([s["source"],s["build"],base64.b64encode(s["raw"]).decode()])+"\n"
        for p in processes:
            p.stdin.write(line)
            p.stdin.flush()
        a,b=[json.loads(p.stdout.readline()) for p in processes]
        Require(a==b and a["source"]==s["source"],"unstable projection")
        Require("fields" in a,a.get("held","unknown projection"))
        return a["fields"]
    return project

def run(args,db):
    coverage=pinned(args.coverage,args.coverage_sha256)
    validation=pinned(args.validation,coverage["validation_sha256"])
    baseline=coverage["baseline"]
    slots=sorted(validation["qualified"])
    seeds={x["slot"]:x for x in coverage["matched"]}
    Require(not coverage["held"] and coverage["requested"]==len(coverage["matched"])==len(slots)
            and sorted(seeds)==slots and slots and validation["baseline"]==baseline
            and sorted(validation["held"])==coverage["unqualified"],"incomplete supervised seeds")
    record=LoadProof(db,baseline,slots[0])
    Require(set(slots).isdisjoint(validation["held"]) and
            set(slots)|set(validation["held"])==set(record["registry"]["rules"]),"partial registry")
    settings=CheckFrozen(record)
    sdk=Path(record["reader"])
    sys.path.insert(0,str(sdk/"src"))
    guard=Path(record["supervisor"]).parent/"Status.json"
    frozen=ReadBytes(guard)
    groups,_,pins=Candidates(json.loads(frozen),None)
    snapshot=Path(validation["snapshot"])
    saved=pinned(snapshot,validation["snapshot_sha256"])
    checks,_,proofpins=Candidates(saved,None)
    Require(proofpins==validation["source_pins"],"changed validation sources")
    controls={tuple(SourceKey(r)):r for g in checks.values() for r in g}
    receipts={sha256(ReadBytes(p)).hexdigest():p for p in args.coverage.parent.glob("Field-*.json")}
    builds={s["build"] for s in seeds.values()}
    Require(len(builds)==1,"mixed builds")
    build=builds.pop()
    shapes={slot:Training(db,record,groups,slot,build)[0] for slot in slots}
    owners=[]
    results=[]
    held=[]
    seen=set()
    for slot in slots:
        Require(LoadProof(db,baseline,slot)==record,"changed registry")
        item=record["registry"]["rules"][slot]
        worker=item["worker"]
        spec=settings["workers"][worker]
        root=Path(spec["root"])
        Clean(root,item["revision"])
        rule=json.loads(ReadBytes(Path(spec["receipts"])/"Enabled.json"))[slot]["rule"]
        Require(digest(rule)==item["rule"],"wrong rule")
        seed=seeds[slot]
        anchor=pinned(receipts[seed["receipt"]],seed["receipt"])
        proof=validation["qualified"][slot]
        Require(proof==dict(item,evidence=proof["evidence"]) and len(proof["evidence"])>=2 and
                anchor["slot"]==slot and anchor["validation_sha256"]==coverage["validation_sha256"]
                and anchor["rule"]==item["rule"] and anchor["revision"]==coverage["revision"]
                and anchor["baseline"]==baseline and anchor["source"]==seed["source"],"wrong supervised proof")
        used=set()
        found=False
        with ExitStack() as stack:
            project=projectors(stack,root,sdk,worker,rule)
            for evidence in proof["evidence"]:
                case=CaseEvidence(controls[tuple(evidence["source"])])
                Require(used.isdisjoint(case["tokens"]) and CaseToken(case["case"])==evidence["case"]
                    and case["case"]["recipe"]==slot,"overlapping validation")
                used.update(case["tokens"])
                owner=digest(dict(baseline=baseline,slot=slot,source=case["source"]))
                CheckOwners(db,worker,[(owner,case["tokens"])])
                owners.append((worker,owner,case["tokens"]))
                for sample,file in zip(case["samples"],evidence["files"],strict=True):
                    fields=project(sample)
                    Require(sample["build"]==build and sorted(fields)==record["fields"][slot] and
                        file==dict(source=sample["source"],checkpoint=sample["checkpoint"],
                            native=digest(sample["native"]),fields=fields),"independent replay changed")
                    CompareNative(worker,fields,sample["native"])
            for group in groups.values():
                for row in group:
                    if row[2]["case"]["recipe"]!=slot:continue
                    case=CaseEvidence(row)
                    Require(used.isdisjoint(case["tokens"]),"validation leakage")
                    CheckOwners(db,worker,[("training",case["tokens"])])
                    owners.append((worker,"training",case["tokens"]))
                    for sample in case["samples"]:
                        source=sample["source"]
                        Require(source not in seen and sample["build"]==build,"duplicate archive or changed build")
                        seen.add(source)
                        try:
                            signature=Shape(sample["raw"])
                            Require([k for k in slots if signature in shapes[k]]==[slot],"ambiguous or unknown shape")
                            fields=project(sample)
                            Require(sorted(fields)==record["fields"][slot],"partial projection")
                            values=CompareNative(worker,fields,sample["native"])
                        except (ValueError,KeyError,TypeError) as error:
                            held.append(dict(slot=slot,source=source,reason=str(error)[:200]))
                            continue
                        if source==seed["source"]:
                            Require(fields==anchor["fields"] and values==seed["fields"],"changed anchor")
                            found=True
                        results.append(dict(slot=slot,source=source,checkpoint=sample["checkpoint"],
                            fields=fields,native=digest(sample["native"])))
        Require(found,"missing supervised anchor")
        Clean(root,item["revision"])
        print(slot,len(results),len(held),flush=True)
    Require(ReadBytes(guard)==frozen and Candidates(json.loads(frozen),None)[2]==pins
            and Candidates(pinned(snapshot,validation["snapshot_sha256"]),None)[2]==proofpins
            and pinned(args.coverage,args.coverage_sha256)==coverage
            and pinned(args.validation,coverage["validation_sha256"])==validation,"changed evidence")
    CheckFrozen(record)
    for slot in slots:Require(LoadProof(db,baseline,slot)==record,"withdrawn qualification")
    for worker,owner,tokens in owners:CheckOwners(db,worker,[(owner,tokens)])
    Clean(ROOT,args.revision)
    summary=dict(revision=args.revision,coverage_sha256=args.coverage_sha256,baseline=baseline,build=build,
        matched=results,held=held,unqualified=coverage["unqualified"],portable_complete=False,native_acceptance="not_established")
    with args.output.open("x",encoding="utf-8") as f:json.dump(summary,f,sort_keys=True,allow_nan=False)
    return 3 if held or coverage["unqualified"] else 0

if __name__=="__main__":
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for name in ("coverage","store","validation","output"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--coverage-sha256",required=True)
    parser.add_argument("--revision",required=True)
    args=parser.parse_args()
    Clean(ROOT,args.revision)
    path=args.store.resolve(strict=True)/"Exposure.sqlite3"
    Require(path.resolve(strict=True)==path and not args.output.exists(),"invalid store or occupied output")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        sys.exit(run(args,db))
