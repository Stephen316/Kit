# SPDX-License-Identifier: MIT
"""Reconcile native definition owners with verified, paired assembly publications."""
import argparse,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from AssemblyReads import Hash,Inputs,Inspect
from OperationFields import Require
from Records import digest
from RetainedCycle import Clean,Publish,ReadBytes,ROOT

def reconcile(folder,entry,assets):
    raw=ReadBytes(folder/"document.json",256*1024*1024)
    receipt=json.loads(ReadBytes(folder/"receipt.json",256*1024*1024))
    Require(sha256(raw).hexdigest()==receipt["neutral_sha256"],"changed document")
    assembly=json.loads(raw)["assembly"]
    definitions=assembly["definitions"]["$tuple"]
    for name,expected in entry["root_constraints"].items():
        rows=[x for x in assembly[name]["$tuple"] if x["owner_definition_id"]==assembly["root_definition_id"]]
        Require(rows==expected,"changed root "+name)
    entry["root_constraint_counts"]={k:len(v) for k,v in entry.pop("root_constraints").items()}
    published={d["attributes"]["native_object_id"]:d for d in definitions}
    native=entry["definitions"]
    Require(len(published)==len(definitions)==len(native)+1 and
        set(published)=={entry["root"],*(d["id"] for d in native)},"different definition roster")
    linked=[l for l in receipt["linked_sources"] if l["path"].count("/assembly/documents/")==1]
    sources={l["document_id"]:l["source"] for l in linked}
    Require(len(sources)==len(linked),"duplicate document identity")
    seen=set()
    count=0
    for d in native:
        actual=published[d["id"]]
        Require(actual["configuration_name"]==d["configuration"],"changed component configuration")
        name=d["source"]
        if name is None:
            Require(not actual["document_id"] and not actual["attributes"]["source_resolved"],
                "unexpected component substitution")
            continue
        child=sources[actual["document_id"]]
        Require(actual["attributes"]["source_resolved"] and actual["source_path"]==child["path"]==name
            and actual["source_sha256"]==child["sha256"]==assets[name]["sha256"],"component owner mismatch")
        seen.add(actual["document_id"])
        count+=1
    Require(seen==set(sources),"unowned assembly document")
    return count

def bind_constraints(entry):
    items={"sldasm:instance:"+str(x["id"]):x for x in entry.get("occurrences",[])}
    states={}
    constraints=entry["root_constraints"]
    for entity in constraints["mate_entities"]:
        path=entity["instance_path"]["$tuple"]
        if not path:
            state="no_occurrence_path"
        elif not items:
            state="unchecked"
        elif all(items[key].get("paired",False) for key in path):
            state="paired_path"
        else:
            state="unpaired_path"
        states[entity["id"]]=state
    for key,link in entry["visual_owners"].get("links",{}).items():
        Require(states[key]=="no_occurrence_path","visual owner would override native path")
        if items:
            item=items["sldasm:instance:"+str(link["occurrence"])]
            Require(item["owner"]==entry["root"] and item["definition"]==link["definition"],
                "inconsistent historical occurrence")
            states[key]="paired_visual" if item.get("paired",False) else "unpaired_visual"
    entry["placement_path_mates"]=[]
    for rule,owners in entry["mate_placements"]["unnamed"].items():
        if not items:continue
        matched=[items["sldasm:instance:"+str(owner["occurrence"])] for owner in owners]
        Require(len(matched)==2 and all(item["owner"]==entry["root"] and
            item["definition"]==owner["definition"] for item,owner in zip(matched,owners)),
            "inconsistent anonymous mate occurrence")
        if all(item.get("paired",False) for item in matched):
            entry["placement_path_mates"].append(rule)
    entry["entity_bindings"]=states
    entry["visual_path_mates"]=[rule["id"] for rule in constraints["mates"]
        if any(states[key]=="paired_visual" for key in rule["entity_ids"]["$tuple"])
        and all(states[key] in ("paired_visual","paired_path") for key in rule["entity_ids"]["$tuple"])]
    entry["paired_path_mates"]=[rule["id"] for rule in constraints["mates"]
        if rule["entity_ids"]["$tuple"] and all(states[key]=="paired_path" for key in rule["entity_ids"]["$tuple"])]

def Coverage(settings,workers,output,reader=None):
    original=settings["assembly_reads"]
    spec=dict(original)
    if reader is not None:spec["root"]=str(reader.resolve(strict=True))
    inputs=Inputs(spec)
    root,_,assets,selected=inputs
    scan=Path(__file__).with_name("NativeDependencies.py").resolve()
    held=[s for s in selected if workers["assembly_read_"+sha256(s.encode()).hexdigest()]["state"]=="held"]
    recover=held if "part_reads" in settings else []
    def inspect_sources(paths):
        return json.loads(subprocess.check_output([sys.executable,"-I","-B",scan],cwd=root,
            input=json.dumps(dict(spec,assets=paths,recover=recover)).encode(),timeout=600))
    entries=inspect_sources(selected)
    if recover:
        Require(all(settings["part_reads"][k]==original[k] for k in ("revision","manifest_sha256","root")),
            "different held component source pins")
        Require(inspect_sources(recover)=={k:entries[k] for k in recover},"unstable held assembly structure")
    Require(set(entries)==set(selected),"incomplete dependency scan")
    counts=dict(definitions=0,matched=0,missing=0,held=0)
    for source in selected:
        label="assembly_read_"+sha256(source.encode()).hexdigest()
        w=workers[label]
        Require(w["source"]==source and w["state"] in ("held","research"),"unfinished assembly")
        entry=entries[source]
        entry["published"]=False
        if "error" in entry:
            counts["held"]+=1
            continue
        definitions=entry["definitions"]
        counts["definitions"]+=len(definitions)
        counts["missing"]+=sum(d["source"] is None for d in definitions)
        if w["state"]=="held":
            counts["held"]+=1
            entry["reason"]=w["summary"]
            if source in recover and workers.get("part_reads",{}).get("state") in ("research","held") and (output/"Parts.json").is_file():
                request=dict(output=str(output),config=digest(settings),spec=spec,sdk=entry["sdk"],
                    definitions=definitions,corpus=inputs[1],assets={d["source"]:assets[d["source"]]
                    for d in definitions if d["source"]})
                helper=Path(__file__).with_name("HeldComponents.py").resolve()
                bindings=json.loads(subprocess.check_output([sys.executable,"-I","-B",helper],cwd=root,
                    input=json.dumps(request).encode(),timeout=1800))
                entry["standalone_parts"]=bindings
                for item in entry["occurrences"]:
                    binding=bindings.get(str(item["definition"]))
                    item["paired"]=bool(binding and binding["state"]=="paired"
                        and binding["configuration"]==item["configuration"])
                entry["paired_occurrences"]=sum(x["paired"] for x in entry["occurrences"])
            bind_constraints(entry)
            continue
        token=digest(dict(root=str(Path(original["root"])),revision=spec["revision"],
            manifest=spec["manifest_sha256"],source=source))
        folder=output/("Assembly-"+token)
        Require(Path(w["detail"])==folder/"document.json","wrong assembly folder")
        marker=json.loads(ReadBytes(output/("Verified-"+token+".json")))
        proof=Inspect(folder,spec,source,inputs)
        Require(marker==dict(token=token,result=proof) and
            proof==Inspect(output/("CheckingAssembly-"+token+"-1"),spec,source,inputs),"unpaired assembly")
        count=reconcile(folder,entry,assets)
        Require(Hash(folder/"document.json")==proof["document"] and Hash(folder/"receipt.json")==proof["receipt"],
            "assembly changed during reconciliation")
        entry.update(published=True,matched=count,receipt=proof["receipt"])
        counts["matched"]+=count
    counts["paired_standalone_definitions"]=sum(b["state"]=="paired" for entry in entries.values()
        for b in entry.get("standalone_parts",{}).values())
    counts["paired_local_occurrences"]=sum(entry.get("paired_occurrences",0) for entry in entries.values())
    counts["available_unpublished"]=counts["definitions"]-counts["matched"]-counts["missing"]
    Require(Inputs(spec)==inputs,"changed dependency inputs")
    return dict(config=digest(settings),revision=spec["revision"],manifest=spec["manifest_sha256"],
        counts=counts,assemblies=entries,portable_complete=False,native_acceptance="not_established")

def Summary(report,path):
    c=report["counts"]
    complete=c["matched"]==c["definitions"] and not c["held"] and not c["missing"]
    return dict(state="research" if complete else "held",detail=str(path),sha256=Hash(path),
        summary=f"{c['matched']}/{c['definitions']} definition links, {c['missing']} missing sources, {c['available_unpublished']} available but unpublished, held assemblies {c['held']}, "
            f"{c['paired_local_occurrences']} local occurrences paired")

def Run(settings,workers,output):
    path=output/"Dependencies.json"
    report=Coverage(settings,workers,output)
    Publish(path,report)
    return Summary(report,path)

if __name__=="__main__":
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for name in ("config","reader","output"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--revision",required=True)
    args=parser.parse_args()
    Clean(ROOT,args.revision)
    raw=ReadBytes(args.config)
    settings=json.loads(raw)
    folder=Path(settings["output"]).resolve(strict=True)
    saved=ReadBytes(folder/"Supervisor.json")
    state=json.loads(saved)
    Require(state["status"]=="settled" and state["config"]==digest(settings),"unsettled or changed config")
    result=Coverage(settings,state["workers"],folder,args.reader)
    Clean(ROOT,args.revision)
    Require(saved==ReadBytes(folder/"Supervisor.json") and raw==ReadBytes(args.config),"changed supervisor")
    with args.output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,sort_keys=True)
    status=Summary(result,args.output.resolve(strict=True))
    print(status["summary"])
    sys.exit(3 if status["state"]=="held" else 0)
