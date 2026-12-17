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

def constraints(model,archive):
    from convert.adapters.solidworks.Core.Adapter import AsmMates,AsmDefinitionId
    from interchange.serialization.EncodeData import ToData
    definitions={x.object_id:x.object_id for x in model.definitions}
    items={x.object_id:x.object_id for x in model.occurrences}
    if len(definitions)!=len(model.definitions) or len(items)!=len(model.occurrences):
        raise ValueError("duplicate native owner")
    owner=AsmDefinitionId(model.root_definition_id)
    if any(x.owner_definition_id!=model.root_definition_id for x in model.mate_lists):
        raise ValueError("unexpected nested mate stream")
    _,entities,rules,groups=AsmMates(model,((model,archive,definitions,items,"<memory>"),))
    paths={"sldasm:instance:"+str(x.object_id):x for x in model.occurrences}
    for entity in entities:
        current=model.root_definition_id
        for key in entity.instance_path:
            item=paths[key]
            if item.owner_definition_id!=current:
                raise ValueError("broken mate occurrence chain")
            current=item.definition_id
    refs=[key for rule in rules for key in rule.entity_ids]
    if sorted(refs)!=sorted(x.id for x in entities):
        raise ValueError("unowned mate entity")
    result={}
    for name,rows in (("mate_entities",entities),("mates",rules),("mate_groups",groups)):
        if len({x.id for x in rows})!=len(rows) or any(x.owner_definition_id!=owner for x in rows):
            raise ValueError("ambiguous root mate ownership")
        result[name]=[ToData(x) for x in rows]
    return result

def visual_owners(model,archive,constraints,root_name):
    import re
    from collections import Counter,defaultdict
    key="ThirdPtyStore/VisualStates"
    if key not in archive.streams:return {}
    data=archive.require(key)
    marker=rb"\xff\xfe\xff\x00\xff\xff\xff\xff.(.{4})\x0b\x80\xff\xfe\xff(.)"
    rows=[]
    for match in re.finditer(marker,data,re.S):
        size=match[2][0]
        i=match.end()
        if size==0:continue
        if not 0<size<255 or data[i+2*size:i+2*size+2]!=bytes(2):return {}
        try:name=data[i:i+2*size].decode("utf-16le")
        except UnicodeError:return {}
        if not re.fullmatch(r"[^/@\x00]+-[0-9]+",name):return {}
        rows.append((int.from_bytes(match[1],"little"),name,i))
    by_id=defaultdict(list)
    for x in model.occurrences:by_id[x.feature_id].append(x)
    if not rows or Counter(f for f,n,i in rows)!=Counter(x.feature_id for x in model.occurrences):return {}
    names=Counter(n.casefold() for f,n,i in rows)
    current={f"{x.name}-{x.reference_number}".casefold():x for x in model.occurrences}
    exact=0
    aliases={}
    families=defaultdict(set)
    for f,n,i in rows:
        if len(by_id[f])!=1 or names[n.casefold()]!=1:continue
        x=by_id[f][0]
        if n.casefold() in current:
            if current[n.casefold()].object_id!=x.object_id:return {}
            exact+=1
        elif x.owner_definition_id==model.root_definition_id:
            aliases[n]=(x,i)
            families[n.rsplit("-",1)[0]].add(x.definition_id)
    if exact<2:return {}
    links={}
    for entity in constraints["mate_entities"]:
        if entity["instance_path"]["$tuple"]:continue
        path=entity["attributes"]["component_path"]
        name,sep,owner=path.partition("@")
        if not sep or owner!=root_name or "/" in path or "@" in owner or name not in aliases:continue
        x,i=aliases[name]
        if len(families[name.rsplit("-",1)[0]])!=1:continue
        links[entity["id"]]=dict(feature=x.feature_id,occurrence=x.object_id,definition=x.definition_id,
            historical=name,offset=i)
    return dict(stream=key,sha256=sha256(data).hexdigest(),records=len(rows),exact_names=exact,
        ambiguous_ids=sorted(k for k,v in by_id.items() if len(v)>1),links=links)

def mate_placements(model,archive,constraints,visual=None):
    import re,struct,math
    poses=[(x,tuple(v for i,v in enumerate(x.transform) if i%4!=3)) for x in model.occurrences]
    entities={e["id"]:e for e in constraints["mate_entities"]}
    cache={}
    result=dict(checked=0,visual_checked=0,conflicts=[],unnamed={})
    marker=rb"\xff{16}\x00{9}..\x01\x00{7}"
    for rule in constraints["mates"]:
        keys=rule["entity_ids"]["$tuple"]
        if len(keys) not in (0,2):continue
        spans=rule["provenance"]["spans"]["$tuple"]
        if len(spans)!=1:continue
        span=spans[0]
        start=span["offset"]
        raw=archive.require(span["stream"])[start:start+span["length"]]
        slots=[m.end() for m in re.finditer(marker,raw,re.S)]
        if (slots or not keys) and len(slots)!=2:continue
        blocks=[m.start() for m in re.finditer(b"\x00\x01\x00\x01",raw) if raw[m.start():m.start()+108]==raw[m.start()+108:m.start()+216]]
        if len(blocks)!=2:continue
        owners=[]
        for pos,end in zip(blocks,blocks[1:]+[len(raw)]):
            i=pos+4
            if slots and not slots[len(owners)]<pos<(slots+[len(raw)])[len(owners)+1]:break
            if i+212>end or raw[i-4:i+104]!=raw[i+104:i+212]:break
            if raw[i+96:i+104]!=struct.pack("<d",1.0):break
            values=struct.unpack_from("<12d",raw,i)
            if not all(map(math.isfinite,values)):break
            if values not in cache:
                candidates=[]
                for x,pose in poses:
                    if not all(map(math.isfinite,pose)):continue
                    if any(abs(a-b)>1e-8 for a,b in zip(values,pose)):continue
                    candidates.append((x,max(abs(a-b) for a,b in zip(values,pose))))
                cache[values]=candidates
            hits=cache[values]
            if len(hits)!=1:break
            x,error=hits[0]
            if error>128*sys.float_info.epsilon or x.owner_definition_id!=model.root_definition_id:break
            owners.append(dict(occurrence=x.object_id,definition=x.definition_id,
                offset=start+i,max_delta=error,placement=values))
        if len(owners)!=2:continue
        if not keys:
            result["unnamed"][rule["id"]]=owners
            continue
        paths=[entities[key]["instance_path"]["$tuple"] for key in keys]
        historical=False
        for index,key in enumerate(keys):
            link=(visual or {}).get("links",{}).get(key)
            if link and not paths[index]:
                paths[index]=["sldasm:instance:"+str(link["occurrence"])]
                historical=True
        if not all(len(p)==1 for p in paths):continue
        if paths==[["sldasm:instance:"+str(x["occurrence"])] for x in owners]:
            result["visual_checked" if historical else "checked"]+=1
        else:result["conflicts"].append(rule["id"])
    if result["conflicts"] or not result["checked"]:result["unnamed"]={}
    return result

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
                archive=SldprtArchive.from_bytes(content)
                model=DecodeNativeAsm(archive,include_tessellation=False)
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
                entry=dict(root=model.root_definition_id,definitions=definitions,root_constraints=constraints(model,archive))
                entry["visual_owners"]=visual_owners(model,archive,entry["root_constraints"],Path(path).stem)
                entry["mate_placements"]=mate_placements(model,archive,entry["root_constraints"],entry["visual_owners"])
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
