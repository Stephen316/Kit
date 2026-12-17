# SPDX-License-Identifier: MIT
"""Follow only resolved assembly definitions in the selected component search tree."""
from pathlib import Path


def Enqueue(entry,search,files,queue,expected,hash_file):
    for edge in entry.get("components",[]):
        try:
            path=Path(edge["path"])
            if not (path.is_absolute() and path.is_relative_to(search) and
                    path.suffix.lower() in (".sldasm",".sldprt") and
                    path.resolve(strict=True)==path and path.is_file()):
                raise ValueError("outside component search tree or redirected")
            if path==Path(entry["source"]):
                raise ValueError("assembly references itself")
            pin=edge["sha256"]
            if not pin or hash_file(path)!=pin or expected.setdefault(path,pin)!=pin:
                raise ValueError("component identity changed")
            if path not in files:
                files[path]=search
                queue.append((path,search))
            edge.update(status="queued",source=str(path))
        except (ValueError,OSError,RuntimeError) as exc:
            edge.update(status="held",reason=str(exc)[:240])
            entry["findings"].append(dict(code="component_held",message=edge["reason"],severity="warning"))
    entry["diagnostics"]=len(entry["findings"])


def Reconcile(documents,errors,output,hash_file,save):
    index={Path(key):key for key in documents}
    parents=[]
    for key,entry in documents.items():
        if not entry.get("components"):
            continue
        parents.append(key)
        for edge in entry["components"]:
            if edge["status"]!="queued":
                continue
            path=Path(edge["source"])
            try:
                child=documents[index[path]]
                if (path.resolve(strict=True)!=path or child["sha256"]!=edge["sha256"]
                        or hash_file(path)!=edge["sha256"] or not child["strict"]
                        or hash_file(output/child["directory"]/"document.json")!=child["document"]):
                    raise ValueError("component failed final source or document check")
                edge.update(status="linked",directory=child["directory"],document=child["document"])
            except (OSError,ValueError,RuntimeError,KeyError) as exc:
                edge.update(status="held",reason=str(exc)[:240])
    changed=True
    while changed:
        changed=False
        for key in parents:
            for edge in documents[key]["components"]:
                if edge["status"]=="linked" and index[Path(edge["source"])] in errors:
                    edge.update(status="linked_with_holds")
                if edge["status"]!="linked" and key not in errors:
                    errors[key]="unresolved component"
                    changed=True
    for key in parents:
        entry=documents[key]
        save(output/entry["directory"]/"receipt.json",entry)
