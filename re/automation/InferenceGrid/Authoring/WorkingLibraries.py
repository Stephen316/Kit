# SPDX-License-Identifier: MIT
"""Queue explicitly pinned external candidates without changing assembly links."""
import json
from pathlib import Path
import subprocess
import sys


def Queue(entry,folder,reader,libraries,files,queue,expected,save,hash_file):
    receipt=folder/"LibraryInput.json"
    save(receipt,entry)
    script=Path(__file__).resolve()
    setup=[str(receipt),hash_file(receipt),str(folder/"document.json"),entry["document"],libraries,reader]
    process=subprocess.run([sys.executable,"-I","-B",script],input=json.dumps(setup).encode(),
                           capture_output=True,timeout=120)
    if process.returncode:
        raise ValueError(process.stderr.decode(errors="replace")[-350:])
    result=json.loads(process.stdout)
    entry["library"]=result
    for candidate in result["components"]:
        if candidate["status"]!="candidate":
            continue
        path=Path(candidate["path"])
        pin=candidate["sha256"]
        if path==Path(entry["source"]) or expected.get(path,pin)!=pin or hash_file(path)!=pin:
            candidate.update(status="held",reason="conflicting or changed component source")
            continue
        expected[path]=pin
        if path not in files:
            files[path]=None
            queue.append((path,None))


def ReconcileLibraries(documents,errors,output,hash_file,save):
    index={Path(key):key for key in documents}
    for key,entry in documents.items():
        library=entry.get("library")
        if not library:
            continue
        for item in library.get("components",[]):
            if item["status"]!="candidate":
                continue
            try:
                path=Path(item["path"])
                source=index[path]
                child=documents[source]
                if (not child["strict"] or path.resolve(strict=True)!=path or
                        child["sha256"]!=item["sha256"] or hash_file(path)!=item["sha256"] or
                        hash_file(output/child["directory"]/"document.json")!=child["document"] or
                        hash_file(Path(key))!=entry["sha256"] or
                        hash_file(output/entry["directory"]/"document.json")!=entry["document"]):
                    raise ValueError("candidate failed final document or source check")
                item.update(status="decoded_candidate",directory=child["directory"],document=child["document"],
                            child_hold=errors.get(source),native_identity="not_established")
            except (ValueError,KeyError,OSError,RuntimeError) as exc:
                item.update(status="held",reason=str(exc)[:240])
        save(output/entry["directory"]/"receipt.json",entry)


def Inspect(entry,reader):
    if not entry["strict"] or not entry.get("components"):
        return
    edges=[edge for edge in entry["components"] if edge["status"]=="queued" and
           Path(edge["path"]).suffix.lower()==".sldprt"]
    if not edges:
        return
    payload=[entry["source"],entry["sha256"],edges,reader]
    try:
        proc=subprocess.run([sys.executable,"-I","-B",Path(__file__).resolve(),"inspect"],
            input=json.dumps(payload).encode(),capture_output=True,timeout=180)
        if proc.returncode:
            raise ValueError(proc.stderr.decode(errors="replace")[-300:])
        inspected=json.loads(proc.stdout)
        if len(inspected)!=len(edges):
            raise ValueError("incomplete assembly metadata comparison")
        for edge,record in zip(edges,inspected,strict=True):
            edge["identity_check"]=record
            if record["status"]=="metadata_conflict":
                edge.update(status="held",reason="assembly and child metadata disagree")
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        for edge in edges:
            edge["identity_check"]=dict(status="held",reason=str(exc)[:240])


def Compare(source,pin,edge,reader):
    from AssemblyDependencyIdentity import Check
    try:
        prefix,number=edge["definition"].rsplit(":",1)
        if prefix!="sldasm:definition" or not number.isdecimal():
            raise ValueError("unsupported assembly definition id")
        return Check(source,pin,int(number),edge["path"],edge["sha256"],reader)
    except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,SyntaxError) as exc:
        return dict(status="held",reason=str(exc)[:240],revision_identity="not_established")


if __name__=="__main__":
    here=Path(__file__).resolve().parent
    sys.path[:0]=[str(here/"Independent"),str(here),str(here.parents[1])]
    if sys.argv[1:]==["inspect"]:
        source,pin,edges,reader=json.load(sys.stdin)
        result=[Compare(source,pin,edge,reader) for edge in edges]
    else:
        from AssemblyLibraryDiscovery import Discover
        inputs=json.load(sys.stdin)
        result=Discover(*inputs,control_revision=None,isolate=True)
        source=json.loads(Path(inputs[0]).read_bytes())["source"]
        for item in result["components"]:
            if item["status"]=="candidate" and Path(item["path"]).suffix.lower()==".sldprt":
                check=Compare(source,result["source_sha256"],item,inputs[-1])
                item["identity_check"]=check
                if check["status"]=="metadata_conflict":
                    item.update(status="held",reason="assembly and candidate metadata disagree")
    print(json.dumps(result,allow_nan=False))
