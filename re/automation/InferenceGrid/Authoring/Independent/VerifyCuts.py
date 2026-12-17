# SPDX-License-Identifier: MIT
import argparse,sys,json,sqlite3,struct
from contextlib import closing
from pathlib import Path
from hashlib import sha256
from collections import Counter
from QualifiedRead import Candidates,CaseEvidence,CheckFrozen,Clean,LoadProof,ReadBytes,Require,ROOT,digest

sys.path.insert(0,str(ROOT/"src"))
from CutTermination import decode,streams,STREAM,SldprtArchive,ParseDisplay,KInformationStream

def challenge(raw,value):
    a=SldprtArchive.from_bytes(raw)
    words=a.streams["swXmlContents/KeyWords"]
    data=a.streams[STREAM]
    display=ParseDisplay(a.get(KInformationStream))
    pos=value["termination_offset"]
    edits={"opposite":(pos,1-value["end_condition"]),"unknown":(pos,7),
        "second":(pos+4,1),"direction":(pos-6,1),"count":(pos-14,0),"tail":(pos+8,12345)}
    if value["depth_offset"] is not None:
        edits["endpoint"]=(value["depth_offset"]+56,0x12345678)
        edits["depth"]=(value["depth_offset"],0x12345678)
    for name,(offset,n) in edits.items():
        changed=bytearray(data)
        struct.pack_into("<I",changed,offset,n)
        try:streams(words,bytes(changed),display)
        except ValueError:continue
        raise ValueError("accepted mutation "+name)
    return sorted(edits)

def check(case):
    results=[]
    for sample in case["samples"]:
        raw=sample["raw"]
        value=decode(raw)
        Require(decode(raw)==value and sha256(raw).hexdigest()==sample["source"],"unstable cut")
        feature,=[f for f in sample["native"]["feature_tree"] if f["name"] in ("BlindCut","ThroughAllCut")]
        op=feature["operation"]
        Require(not feature["suppressed"] and not op["both_directions"] and not op["reverse_direction"]
            and op["end_condition"]==value["end_condition"],"wrong termination")
        if value["end_condition"]==0:
            dimension,=[d for d in feature["dimensions"] if d["name"]=="cut_depth_mm"]
            Require(feature["name"]=="BlindCut" and value["depth_m"]==dimension["system_value"]==op["depth_m"],
                "wrong blind depth")
        else:
            Require(feature["name"]=="ThroughAllCut" and value["depth_m"] is None and op["depth_m"]==0
                and all(d["name"]!="cut_depth_mm" for d in feature["dimensions"]),"unexpected depth")
        results.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],native=digest(sample["native"]),**value))
    Require({v["end_condition"] for v in results}=={0,1},"incomplete transitions")
    return results

def run(args,db):
    record=LoadProof(db,args.baseline,"P04")
    CheckFrozen(record)
    guard=Path(record["supervisor"]).parent/"Status.json"
    frozen=ReadBytes(guard)
    groups,_,pins=Candidates(json.loads(frozen),None)
    rows=[r for group in groups.values() for r in group if r[2]["case"]["recipe"]=="P04"]
    results=[]
    held=[]
    probes={}
    used=set()
    for i,row in enumerate(rows):
        case=CaseEvidence(row)
        Require(used.isdisjoint(case["tokens"]),"overlapping case")
        used.update(case["tokens"])
        try:
            values=check(case)
        except (ValueError,TypeError,KeyError) as error:
            held.append(dict(source=case["source"],reason=str(error)))
            print(i,str(error),flush=True)
            continue
        if i in (0,59,60):
            for j in (0,1,len(values)-1):
                probes[values[j]["source"]]=challenge(case["samples"][j]["raw"],values[j])
        results.append(dict(case=case["source"],saves=values))
    CheckFrozen(record)
    Clean(ROOT,args.revision)
    Require(rows and frozen==ReadBytes(guard) and Candidates(json.loads(frozen),None)[2]==pins
        and LoadProof(db,args.baseline,"P04")==record,"changed cut evidence")
    counts=Counter(v["end_condition"] for c in results for v in c["saves"])
    report=dict(revision=args.revision,baseline=args.baseline,counts=dict(counts),matched=results,held=held,
        challenges=probes,registry_admission=False,native_acceptance="not_established")
    with args.output.open("x",encoding="utf-8") as f:json.dump(report,f,sort_keys=True,allow_nan=False)
    print(len(results),counts,len(held),flush=True)
    return 3 if held else 0

if __name__=="__main__":
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for name in ("store","output"):parser.add_argument("--"+name,type=Path,required=True)
    for name in ("baseline","revision"):parser.add_argument("--"+name,required=True)
    args=parser.parse_args()
    Clean(ROOT,args.revision)
    path=args.store.resolve(strict=True)/"Exposure.sqlite3"
    Require(path.resolve(strict=True)==path and not args.output.exists(),"invalid store or occupied output")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        sys.exit(run(args,db))
