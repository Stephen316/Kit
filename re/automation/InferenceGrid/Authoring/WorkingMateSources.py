# SPDX-License-Identifier: MIT
"""Trace native mate record endpoints to independently read component documents."""
from hashlib import sha256
import json
from pathlib import Path


def Check(condition,reason):
    if not condition:
        raise ValueError(reason)


def Read(path,pin):
    data=path.read_bytes()
    Check(path.resolve(strict=True)==path.absolute() and sha256(data).hexdigest()==pin,"mate binding input changed")
    return json.loads(data)


def Unique(rows,key):
    result={key(r):r for r in rows}
    Check(len(result)==len(rows),"ambiguous assembly identity")
    return result


def Bind(entry,documents,output,hash_file):
    directory=output/entry["directory"]
    placement=entry["assembly_placement"]
    Check(entry["strict"] and placement["status"]=="source_consistent"
          and hash_file(Path(entry["source"]))==entry["sha256"],"strict assembly placement unavailable")
    audit=Read(directory/"AssemblyPlacement.json",placement["sha256"])["audit"]
    doc=Read(directory/"document.json",entry["document"])
    Check(audit["source_sha256"]==doc["source"]["sha256"]==entry["sha256"],"assembly hash differs")
    assembly=doc["assembly"]
    definitions=Unique(assembly["definitions"]["$tuple"],lambda v:v["id"])
    instances=Unique(assembly["instances"]["$tuple"],lambda v:v["id"])
    entities=Unique(assembly["mate_entities"]["$tuple"],lambda v:v["id"])
    occurrences=Unique(audit["occurrences"],lambda v:v["id"])
    components=Unique(entry["components"],lambda v:v["definition"])
    records=Unique(audit["mates"],lambda v:(v["owner_definition_id"],v["stream"],v["record_offset"],v["record_length"]))
    parts={}
    def Component(identity):
        if identity in parts:
            return parts[identity]
        edge=components[identity]
        definition=definitions[identity]
        Check(edge["status"] in ("linked","linked_with_holds"),"unlinked component")
        child=documents[edge["source"]]
        Check(child["strict"] and child["directory"]==edge["directory"] and child["document"]==edge["document"]
              and edge["document_id"]==definition["document_id"] and edge["source"]==definition["source_path"]
              and edge["sha256"]==definition["source_sha256"]==child["sha256"]==hash_file(Path(edge["source"])),
              "component source differs")
        target=Read(output/child["directory"]/"document.json",child["document"])
        Check(target["source"]["sha256"]==edge["sha256"],"component document differs")
        config=definition["configuration_name"]
        selected=[c for c in target["configurations"]["$tuple"] if c["name"]==config]
        Check(config and len(selected)==1 and edge["configuration"]==config,"component configuration unresolved")
        parts[identity]=dict(source=child["sha256"],document=child["document"],directory=child["directory"],
                             configuration=config,configuration_id=selected[0]["id"],link_status=edge["status"])
        return parts[identity]

    def Endpoint(owner,entity,native):
        route=native["occurrence_ids"]
        ids=["sldasm:instance:"+str(i) for i in route]
        Check(ids and entity["owner_definition_id"]==owner and entity["instance_path"]["$tuple"]==ids
              and entity["attributes"]["component_path"]==native["component_path"],"mate occurrence path differs")
        chain=[];seen={owner}
        for number,instance_id in zip(route,ids,strict=True):
            instance=instances[instance_id];occ=occurrences[number]
            target=instance["definition_id"]
            Check(owner==instance["owner_definition_id"]=="sldasm:definition:"+str(occ["owner_definition_id"])
                  and target=="sldasm:definition:"+str(occ["definition_id"]) and target not in seen
                  and instance["suppressed"] is False,"broken, cyclic or suppressed mate path")
            component=Component(target)
            Check(instance["configuration_name"]==component["configuration"],"mate configuration differs")
            chain.append(dict(instance=instance_id,definition=target,component=component,local_matrix_mm=occ["matrix_mm"]))
            seen.add(target);owner=target
        return dict(entity=entity["id"],chain=chain,topology="unresolved",frame="unresolved")

    rows=[];held=[]
    for mate in assembly["mates"]["$tuple"]:
        try:
            span,=mate["provenance"]["spans"]["$tuple"]
            key=(mate["attributes"]["native_owner_definition_id"],span["stream"],span["offset"],span["length"])
            record=records.pop(key)
            Check(mate["owner_definition_id"]=="sldasm:definition:"+str(key[0])
                  and mate["attributes"]["native_kind"]==record["kind"] and record["entities"],"mate identity differs")
            ends=[Endpoint(mate["owner_definition_id"],entities[i],n)
                  for i,n in zip(mate["entity_ids"]["$tuple"],record["entities"],strict=True)]
            rows.append(dict(mate=mate["id"],kind=record["kind"],span=span,entities=ends))
        except (ValueError,TypeError,KeyError,OSError) as exc:
            held.append(dict(mate=mate["id"],reason=str(exc)[:240]))
    return dict(source=entry["sha256"],document=entry["document"],placement=placement["sha256"],
                mates=rows,holds=held,unmatched_records=len(records),topology="unresolved",native_acceptance="not_established")


def Attach(documents,errors,output,hash_file,save):
    for key,entry in documents.items():
        if not entry.get("assembly_placement",{}).get("mates"):
            continue
        folder=output/entry["directory"]
        try:
            links=Bind(entry,documents,output,hash_file)
            path=folder/"MateSources.json"
            save(path,links)
            summary=dict(status="partial" if links["holds"] or links["unmatched_records"] else "linked",
                         mates=len(links["mates"]),entities=sum(len(m["entities"]) for m in links["mates"]),
                         artifact=path.name,sha256=hash_file(path),topology="unresolved",native_acceptance="not_established")
        except (OSError,ValueError,TypeError,KeyError,RuntimeError) as exc:
            summary=dict(status="held",reason=str(exc)[:240])
        if summary["status"]!="linked":
            errors[key]=", ".join(filter(None,[errors.get(key),"incomplete mate source links"]))
        try:
            from Independent.AssemblyMatePlacements import Direct
            placements=Direct(entry,documents,output,hash_file)
            path=folder/"MatePlacements.json"
            save(path,placements)
            rows=placements["rows"]
            verified=sum(item["status"]=="source_consistent" for item in rows)
            entry["mate_placements"]=dict(artifact=path.name,sha256=hash_file(path),verified=verified,
                held=len(rows)-verified,scope=placements["semantic_scope"],topology="unresolved")
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError) as exc:
            entry["mate_placements"]=dict(status="held",reason=str(exc)[:240])
        entry["mate_sources"]=summary
        save(folder/"receipt.json",entry)


def Plan(documents,run,revision,hash_file):
    import subprocess,sys
    sources={}
    for entry in documents.values():
        link=entry.get("mate_sources",{})
        if link.get("status")!="linked" or not link.get("mates"):
            continue
        path=run/"Output"/entry["directory"]/"MateSources.json"
        evidence=Read(path,link["sha256"])
        Check(evidence==Bind(entry,documents,run/"Output",hash_file),"mate evidence no longer matches working components")
        sources[entry["sha256"]]=dict(document=entry["document"],links=link["sha256"],
                                      kinds=sorted({m["kind"] for m in evidence["mates"]}))
    if not sources:
        return None
    child=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),str(run),revision],
                         input=json.dumps(sources).encode(),capture_output=True,timeout=600)
    if child.returncode:
        raise ValueError(child.stderr.decode(errors="replace")[-300:])
    return json.loads(child.stdout)


if __name__=="__main__":
    import sys
    root=Path(__file__).resolve().parents[4]
    sys.path[:0]=[str(root/"re/automation"),str(root/"re/automation/ApplicationWorkers"),str(root/"src")]
    from InferenceGrid.Authoring.AssemblyMatePreparation import Prepare,VerifyPrepared
    from InferenceGrid.Authoring.ProgressCapture import Write
    run=Path(sys.argv[1]).resolve(strict=True)
    revision=sys.argv[2]
    sources=json.load(sys.stdin)
    family="coincident" if any("coincident" in source["kinds"] for source in sources.values()) else "parallel"
    directory=run/"MateControls"
    receipt=run/"MateControls.json"
    reused=receipt.exists()
    if reused:
        Check(receipt.resolve(strict=True)==receipt,"redirected mate control receipt")
        prepared=json.loads(receipt.read_bytes())
        Check(prepared["source_revision"]==revision and prepared["source_root"]==str(root)
              and prepared["family"]==family and prepared["working_sources"]==sources,"mate control owners changed")
        for role,entry in prepared["roles"].items():
            Check(role in ("training","validation") and Path(entry["request"])==directory/role/"Request.json"
                  and Path(entry["plan"])==directory/role/"Prepared"/"AuthoringPlan.json","redirected mate control role")
        VerifyPrepared(prepared)
    else:
        prepared=Prepare(root,revision,directory,family)
        prepared.update(working_sources=sources)
        Write(receipt,prepared)
    print(json.dumps(dict(status="prepared",purpose=family+" face endpoint calibration",
        artifact=receipt.name,sha256=sha256(receipt.read_bytes()).hexdigest(),reused=reused,
        sources=sorted(sources),capture_authorized=False,topology="unresolved",registry_admission=False)))
