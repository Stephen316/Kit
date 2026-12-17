# SPDX-License-Identifier: MIT
"""Compare a pinned working reader's construction line with retained native sketches."""
import json
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from hashlib import sha256
from pathlib import Path

here=Path(__file__).resolve().parent
if __name__=="__main__":sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]

from OperationFields import ReadBytes, Require
from ReplayRetained import Candidates, SourceKey
from Records import digest
from SketchCircleGeometry import Close
from SketchLengthTransfer import Preflight
import SketchRevolveDetail as Detail
from VerifyRules import CheckFrozen


def Worker(reader,inputs):
    from ProgressCapture import Worktree
    root=Path(reader["root"]).resolve(strict=True);Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json");Require(sha256(manifest).hexdigest()==reader["manifest_sha256"],"working reader manifest changed")
    sys.path.insert(0,str(root/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong working reader")
    output={}
    for item in inputs:
        raw=ReadBytes(Path(item["path"]));Require(sha256(raw).hexdigest()==item["source"],"working reader source changed")
        value=Detail.Detail(raw);line=value["construction"]
        Require(line is not None,"working reader construction line unavailable")
        output[item["source"]]=line
        Require(ReadBytes(Path(item["path"]))==raw,"working reader source changed")
    Require(ReadBytes(root/"re/automation/Corpus.json")==manifest,"working reader manifest changed")
    Worktree(root,reader["revision"])
    return output


def AxisReceipt(sample):
    native=sample["native"];sketches=native["sketches"]
    Require(len(sketches)==1,"native axis sketch ambiguous")
    features=[f for f in native["feature_tree"] if f.get("type")=="Revolution"]
    Require(len(features)==1 and not any(features[0].get(k) for k in ("suppressed","error_code","warning")),"native revolve owner ambiguous")
    operation=features[0].get("operation")
    Require(isinstance(operation,dict) and operation.get("kind")=="revolve","native revolve operation unavailable")
    receipt=operation.get("selected_axis")
    if receipt is None:return dict(status="not_established")
    Require(isinstance(receipt,dict) and receipt.get("status") in ("measured","held"),"native axis receipt malformed")
    if receipt["status"]=="held":return dict(status="not_established")
    segment_id=receipt.get("segment_id")
    Require(isinstance(segment_id,list) and len(segment_id)==2 and all(type(i) is int for i in segment_id)
            and receipt.get("segment_type")==0 and receipt.get("construction") is True
            and receipt.get("sketch_name")==sketches[0].get("name") and type(receipt.get("selection_type")) is int
            and receipt["selection_type"]==operation.get("axis_type"),"native selected axis receipt contradicts sketch")
    segments=[e for e in sketches[0]["entities"] if e.get("id")==segment_id]
    Require(len(segments)==1 and segments[0].get("type")==0 and segments[0].get("construction") is True,
            "native selected axis does not identify a unique construction segment")
    return dict(status="matched_source_receipt",segment_id=segment_id,sketch_name=receipt["sketch_name"],
                selection_type=receipt["selection_type"],feature=features[0]["name"])


def ReadRole(cases,rows,db,allowed,cache,build,reader):
    expected=[]
    with tempfile.TemporaryDirectory(prefix="kit-sketch-revolve-") as temp:
        for case in cases:
            key=tuple(case["source"]);Require(key in rows,"missing pinned source")
            bound=Preflight(db,rows[key],checkpoint_index=cache,training=allowed)
            Require(bound["source"]==case["source"] and set(bound["tokens"])==set(case["tokens"]),"construction evidence source changed")
            for sample in bound["samples"]:
                Require(sample["build"]==build and "archive:"+sample["source"] in bound["tokens"]
                        and "checkpoint:"+sample["checkpoint"] in bound["tokens"],"native construction source or build differs")
                sketches=sample["native"]["sketches"];Require(len(sketches)==1,"ambiguous native sketch")
                native=[e for e in sketches[0]["entities"] if e["construction"] and e["type"]==0]
                Require(len(native)==1,"ambiguous native construction line")
                path=Path(temp)/(sample["source"]+".SLDPRT");path.write_bytes(sample["raw"])
                expected.append(dict(path=str(path),source=sample["source"],checkpoint=sample["checkpoint"],
                                     start=native[0]["start_world_mm"],end=native[0]["end_world_mm"],axis=AxisReceipt(sample)))
        Require(len({e["source"] for e in expected})==len(expected),"overlapping construction archives")
        process=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"worker"],
                               input=json.dumps(dict(reader=reader,inputs=expected)).encode(),capture_output=True,timeout=120)
        Require(process.returncode==0,"working reader construction worker failed: "+process.stderr.decode(errors="replace")[-400:])
        output=json.loads(process.stdout);Require(set(output)=={e["source"] for e in expected},"construction worker roster differs")
        observations=[]
        for e in expected:
            line=output[e["source"]];a=line["start_world_mm"];b=line["end_world_mm"]
            Require((Close(a,e["start"]) and Close(b,e["end"])) or (Close(a,e["end"]) and Close(b,e["start"])),"native construction line contradicts working reader")
            observations.append(dict(source=e["source"],checkpoint=e["checkpoint"],line=line,axis=e["axis"]))
        return observations


def Learn(store_path,baseline,build,reader):
    base=Detail.Learn(store_path,baseline,build);store=Path(store_path).absolute()
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();frozen=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(frozen is not None,"unknown frozen registry");record=json.loads(frozen[0]);Require(digest(record)==baseline,"changed frozen registry");CheckFrozen(record)
        guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())],"native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None);rows={tuple(SourceKey(r)):r for group in groups.values() for r in group}
        allowed=frozenset(r[0] for r in db.execute("select token from exposure group by token having min(owner)='training' and max(owner)='training'"));cache={}
        training=ReadRole(base["training"],rows,db,allowed,cache,build,reader)
        lines=[]
        for observation in training:
            line=observation["line"];signature=[line["start_local_mm"],line["end_local_mm"]]
            if signature not in lines:lines.append(signature)
        Require(lines,"missing working reader construction observations")
        candidate=dict(base["candidate"],construction_lines=lines);pin=digest(candidate)
        challenge=ReadRole(base["challenge"],rows,db,allowed,cache,build,reader)
        Require(digest(candidate)==pin,"construction candidate changed before challenge")
        mismatches=[o for o in challenge if [o["line"]["start_local_mm"],o["line"]["end_local_mm"]] not in lines]
        CheckFrozen(record);Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"construction training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,working_reader=reader,base=base,candidate=candidate,frozen_candidate=pin,
                    training=training,challenge=challenge,counterexamples=mismatches,axis_link_status="not_established",
                    qualification="independent unexposed validation required",publication=False,native_acceptance="not_established")


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required" and not training["counterexamples"]
            and digest(training["candidate"])==training["frozen_candidate"] and training["training"] and training["challenge"],"invalid construction training")
    base=Detail.FreezeCandidate(training["base"]);program=dict(base["program"])
    Require(all(training["candidate"].get(k)==v for k,v in training["base"]["candidate"].items() if k!="construction_lines"),"detail candidate changed")
    program["candidate"]=training["candidate"];program["training_sha256"]=digest(training);program["working_reader"]=training["working_reader"]
    return dict(program=program,sha256=digest(program))


def Project(path,source_pin,program,program_pin,source_build,reader):
    Require(reader==program.get("working_reader"),"working reader differs from construction training")
    return Detail.Project(path,source_pin,program,program_pin,source_build,reader)


if __name__=="__main__":
    if sys.argv[1:]!=["worker"]:raise SystemExit("unknown construction worker")
    payload=json.load(sys.stdin);print(json.dumps(Worker(payload["reader"],payload["inputs"]),allow_nan=False))
