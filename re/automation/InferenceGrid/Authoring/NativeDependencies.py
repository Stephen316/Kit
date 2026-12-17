# SPDX-License-Identifier: MIT
"""Read the native definition roster even when an assembly cannot be published."""
import json,sys,tempfile
from pathlib import Path,PureWindowsPath
from hashlib import sha256
root=Path.cwd()
sys.path[:0]=[str(root/"src"),str(root/"re/automation")]
from SolidworksReader import load_manifest,read_tree,pinned_asset,read_pinned_blob,open_blob_batch,assembly_sources,reader_state
from convert.adapters.base import ReadOptions
from convert.adapters.solidworks.Core.Adapter import SldprtArchive,DecodeNativeAsm,ComponentFile,ResolvedPath

def placements(model):
    from convert.adapters.solidworks.Core.Adapter import AsmInstances
    from math import isfinite
    rows=[]
    known={d.object_id:d for d in model.definitions}
    seen=set()
    for item,instance in zip(model.occurrences,AsmInstances(model),strict=True):
        if item.object_id in seen or known[item.owner_definition_id].document_type!="ASSEMBLY":
            raise ValueError("ambiguous occurrence owner")
        seen.add(item.object_id)
        definition=known[item.definition_id]
        v=item.transform
        if len(v)!=16 or not all(isfinite(x) for x in v):
            raise ValueError("invalid native placement")
        matrix=list(instance.transform.values)
        if matrix!=[v[4*c+r]*(1000.0 if c==3 and r<3 else 1.0) for r in range(4) for c in range(4)]:
            raise ValueError("changed occurrence placement")
        rows.append(dict(id=item.object_id,definition=item.definition_id,owner=item.owner_definition_id,
            name=instance.name,configuration=item.configuration_name,configuration_id=item.configuration_id,
            suppressed=item.suppressed,hidden=item.hidden,order=item.order,transform_mm=matrix))
    return rows

def scan():
    spec=json.load(sys.stdin)
    manifest,raw=load_manifest(root/"re/automation/Corpus.json")
    entries=read_tree(root,manifest["source_revision"])
    before=reader_state(root)
    if before[2]!=spec["revision"] or sha256(raw).hexdigest()!=spec["manifest_sha256"]:
        raise ValueError("assembly reader pin mismatch")
    report={}
    with open_blob_batch(root) as process:
        for path in spec["assets"]:
            asset=pinned_asset(manifest,entries,path)
            content=read_pinned_blob(process,asset)
            try:
                model=DecodeNativeAsm(SldprtArchive.from_bytes(content),include_tessellation=False)
                definitions=[]
                with tempfile.TemporaryDirectory() as work:
                    folder=Path(work).resolve()
                    (_,labels,pins),_=assembly_sources(manifest,entries,process,asset,folder)
                    index=ComponentFile("",ReadOptions(values={"component_search_root":str(folder)}))
                    for d in model.definitions:
                        if d.object_id==model.root_definition_id:continue
                        target=ResolvedPath(d.source_path,index)
                        logical=labels[target] if target else None
                        if target and sha256(target.read_bytes()).hexdigest()!=pins[logical]["sha256"]:
                            raise ValueError("changed staged component")
                        definitions.append(dict(id=d.object_id,kind=d.document_type,
                            configuration=d.configuration_name,name=PureWindowsPath(d.source_path).name,
                            source=logical))
                entry=dict(root=model.root_definition_id,definitions=definitions)
                if path in spec.get("recover",[]):
                    entry["occurrences"]=placements(model)
                    entry["sdk"]=sha256(json.dumps(before[0],sort_keys=True,separators=(",",":")).encode()).hexdigest()
                report[path]=entry
            except (OSError,ValueError,KeyError,TypeError) as error:
                report[path]=dict(error=str(error)[:200])
    if reader_state(root)!=before or raw!=(root/"re/automation/Corpus.json").read_bytes():
        raise ValueError("assembly sources changed")
    print(json.dumps(report,sort_keys=True))

if __name__=="__main__":
    scan()
