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


if __name__=="__main__":
    here=Path(__file__).resolve().parent
    sys.path[:0]=[str(here/"Independent"),str(here),str(here.parents[1])]
    from AssemblyLibraryDiscovery import Discover
    print(json.dumps(Discover(*json.load(sys.stdin),control_revision=None,isolate=True),allow_nan=False))
