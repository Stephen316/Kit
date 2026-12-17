# SPDX-License-Identifier: MIT
"""Resolve hole sketch frames only for exact retained native sources."""
import json
import math
import sqlite3
import subprocess
import sys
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
from SketchHoleProfile import Typed, Observe
from VerifyRules import CheckFrozen


def Frame(native,typed):
    Require(native["name"]==typed["owner_name"] and native["support_type"]==2,"native face sketch differs")
    circles=[e for e in native["entities"] if e["type"]==1 and e["construction"] is False]
    Require(len(circles)==1,"native circle ambiguous");circle=circles[0];t=native["model_to_sketch_transform"]
    Require(len(t)==16 and all(type(v) in (int,float) and math.isfinite(v) for v in t)
            and math.isclose(t[12],1,abs_tol=1e-10) and all(math.isclose(v,0,abs_tol=1e-12) for v in t[13:]),"unsupported native frame")
    axes=[[t[i],t[3+i],t[6+i]] for i in range(3)]
    Require(all(math.isclose(sum(v*v for v in a),1,rel_tol=1e-10,abs_tol=1e-10) for a in axes)
            and all(abs(sum(a*b for a,b in zip(u,v)))<=1e-10 for u,v in ((axes[0],axes[1]),(axes[0],axes[2]),(axes[1],axes[2]))),"native frame not orthonormal")
    cross=[axes[0][1]*axes[1][2]-axes[0][2]*axes[1][1],axes[0][2]*axes[1][0]-axes[0][0]*axes[1][2],axes[0][0]*axes[1][1]-axes[0][1]*axes[1][0]]
    Require(Close(cross,axes[2]),"native frame is not right handed")
    origin=[-1000*sum(t[9+j]*axes[j][i] for j in range(3)) for i in range(3)]
    center=[origin[i]+typed["center_local_mm"][0]*axes[0][i]+typed["center_local_mm"][1]*axes[1][i] for i in range(3)]
    Require(Close(center,circle["center_world_mm"]) and math.isclose(typed["radius_mm"],circle["radius_mm"],rel_tol=1e-10,abs_tol=1e-9),"native frame and source circle differ")
    return dict(origin=origin,x_axis=axes[0],y_axis=axes[1],normal=axes[2],center_world_mm=center)


def Worker(reader,targets):
    from ProgressCapture import Worktree
    root=Path(reader["root"]).resolve(strict=True);Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json");Require(sha256(manifest).hexdigest()==reader["manifest_sha256"],"working reader manifest changed")
    sys.path.insert(0,str(root/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong working reader")
    result={}
    for pin,path in targets.items():
        try:
            raw=ReadBytes(Path(path));Require(sha256(raw).hexdigest()==pin,"working source changed")
            value=Typed(raw);Require(ReadBytes(Path(path))==raw,"working source changed");result[pin]=dict(status="typed",fields=value)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError) as exc:result[pin]=dict(status="held",reason=str(exc)[:240])
    Require(ReadBytes(root/"re/automation/Corpus.json")==manifest,"working reader manifest changed");Worktree(root,reader["revision"])
    return result


def ProjectExact(store_path,baseline,build,working_reader,targets):
    store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    paths={pin:str(Path(path).absolute()) for pin,path in targets.items()}
    Require(all(isinstance(pin,str) and len(pin)==64 for pin in paths),"invalid source pins")
    if not paths:return dict(status="complete",targets={},publication=False,native_acceptance="not_established")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();frozen=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(frozen is not None,"unknown frozen registry");record=json.loads(frozen[0]);Require(digest(record)==baseline,"changed frozen registry");CheckFrozen(record)
        retained=Path(record["reader"]).resolve(strict=True)/"src";sys.path.insert(0,str(retained));import convert
        Require(Path(convert.__file__).resolve().is_relative_to(retained),"wrong retained reader")
        guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())],"native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None);rows=sorted((r for g in groups.values() for r in g if r[2]["case"]["recipe"]=="hole-simple"),key=lambda r:tuple(SourceKey(r)))
        allowed=frozenset(r[0] for r in db.execute("select token from exposure group by token having min(owner)='training' and max(owner)='training'"));cache={};matched={pin:[] for pin in paths};failures={pin:[] for pin in paths}
        for row in rows:
            hits=[]
            try:
                case=Preflight(db,row,checkpoint_index=cache,training=allowed)
                hits=[s for s in case["samples"] if s["source"] in paths]
                if not hits:continue
                Observe(case,build)
                for sample in hits:
                    Require(sample["build"]==build and "archive:"+sample["source"] in case["tokens"]
                            and "checkpoint:"+sample["checkpoint"] in case["tokens"],"source receipt not bound")
                    matched[sample["source"]].append(sample)
            except (ValueError,TypeError,KeyError,OSError) as exc:
                for sample in hits:failures[sample["source"]].append(str(exc)[:180])
                continue
        process=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"worker"],
                               input=json.dumps(dict(reader=working_reader,targets=paths)).encode(),capture_output=True,timeout=120)
        Require(process.returncode==0,"working reader frame worker failed: "+process.stderr.decode(errors="replace")[-400:])
        typed=json.loads(process.stdout);Require(set(typed)==set(paths),"working reader roster differs")
        result={}
        for pin,path in paths.items():
            try:
                Require(not failures[pin],"contradictory or incomplete relevant native receipt")
                Require(len(matched[pin])==1,"no unique training-owned native source receipt")
                sample=matched[pin][0];Require(typed[pin]["status"]=="typed","working hole decoding held")
                value=typed[pin]["fields"];native=[s for s in sample["native"]["sketches"] if s["name"]==value["owner_name"]]
                Require(len(native)==1,"native sketch owner ambiguous");frame=Frame(native[0],value)
                Require(sha256(ReadBytes(Path(path))).hexdigest()==pin,"working source changed")
                result[pin]=dict(status="measured_source",source=pin,checkpoint=sample["checkpoint"],build=build,
                                 baseline=baseline,working_reader=working_reader,owner=value["owner"],frame=frame,
                                 support_type="native_face",support_owner_status="not_established",
                                 evidence_basis="exact_retained_source",publication=False,native_acceptance="not_established")
            except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError) as exc:
                result[pin]=dict(status="held",reason=str(exc)[:240],publication=False,native_acceptance="not_established")
        CheckFrozen(record);Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"retained evidence changed")
        return dict(status="complete",targets=result,publication=False,native_acceptance="not_established")


if __name__=="__main__":
    if sys.argv[1:]!=["worker"]:raise SystemExit("unknown hole frame worker")
    payload=json.load(sys.stdin);print(json.dumps(Worker(payload["reader"],payload["targets"]),allow_nan=False))
