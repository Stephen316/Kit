# SPDX-License-Identifier: MIT
"""Plan pinned document reads and collect their paired outputs under supervisor ownership."""
import argparse,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from AssemblyReads import Hash,Inputs
from CycleContext import Load
from OperationFields import Require
from Records import digest
from RetainedCycle import Clean,Publish,ReadBytes,ROOT

def plan(spec,requested):
    root,_,assets,assemblies=Inputs(spec)
    supported={k for k,a in assets.items() if a.get("format") in ("sldasm","sldprt") and a["kind"]=="native"}
    selected=set(requested or supported)
    Require(selected and selected<=supported,"unknown or non-native source")
    scanned=set()
    errors={}
    while pending:=sorted((selected & set(assemblies))-scanned):
        raw=subprocess.check_output([sys.executable,"-I","-B",Path(__file__).with_name("NativeDependencies.py").resolve()],
            cwd=root,input=json.dumps(dict(spec,assets=pending)).encode(),timeout=600)
        result=json.loads(raw)
        Require(set(result)==set(pending),"incomplete assembly plan")
        for source,row in result.items():
            scanned.add(source)
            if "error" in row:
                errors[source]=row["error"]
                continue
            for d in row["definitions"]:
                child=d["source"]
                if child is None:continue
                Require(child in supported,"unsupported dependency")
                selected.add(child)
    return sorted(scanned),sorted(selected-scanned),errors

def collect(settings,workers,output):
    documents={}
    holds={k:v["summary"] for k,v in workers.items() if v["state"]=="held"}
    holds.update(settings["document_index"]["errors"])
    reports={}
    for key in ("assembly_dependencies","component_checks","part_reads"):
        if key in workers and workers[key].get("detail"):
            path=Path(workers[key]["detail"])
            Require(path.parent==output and Load(path)["config"]==digest(settings),"foreign index evidence")
            reports[path.name]=Hash(path)
    def record(source,folder,peer,proof):
        files={}
        for name,key in (("document.json","document"),("receipt.json","receipt")):
            value=Hash(folder/name)
            Require(value==proof[key]==Hash(peer/name),"changed paired output")
            files[name]=value
        count=proof["unresolved"] if "unresolved" in proof else proof["counts"]["unresolved"]
        Require(type(count) is int and count>=0,"invalid unresolved count")
        if count:holds[source]=f"{count} unresolved reader findings"
        documents[source]=dict(directory=folder.relative_to(output).as_posix(),sha256=files,unresolved=count)
    if "Parts.json" in reports:
        rows=Load(output/"Parts.json")["entries"]
        for source in settings["part_reads"]["assets"]:
            row=rows[source]
            if row["state"]!="research":
                holds[source]=row.get("reason","part held")
                continue
            folder=output/("Part-"+row["token"])
            record(source,folder/"First",folder/"Second",row["result"])
    for source in settings.get("assembly_reads",{}).get("assets",[]):
        worker=workers.get("assembly_read_"+sha256(source.encode()).hexdigest(),{})
        if worker.get("state")!="research":
            holds[source]=worker.get("summary","assembly held")
            continue
        folder=Path(worker["detail"]).parent
        token=folder.name.removeprefix("Assembly-")
        proof=Load(output/("Verified-"+token+".json"))["result"]
        Require(proof["source"]==source,"wrong assembly owner")
        record(source,folder,output/("CheckingAssembly-"+token+"-1"),proof)
    for k in ("part_reads","assembly_reads"):
        for source in settings.get(k,{}).get("assets",[]):
            if source not in documents:holds.setdefault(source,"missing paired publication")
    if "part_reads" in settings:
        spec=settings["part_reads"]
        selected={s:documents[s] for s in spec["assets"] if s in documents}
        if selected:
            request=json.dumps(dict(spec=spec,documents=selected,output=str(output))).encode()
            script=Path(__file__).with_name("SpatialPoints.py").resolve()
            def spatial():
                return json.loads(subprocess.check_output([sys.executable,"-I","-B",script],
                    cwd=spec["root"],input=request,timeout=600))
            points=spatial()
            Require(set(points)==set(selected) and points==spatial(),"unstable spatial point evidence")
            for source,entry in points.items():
                if "error" in entry:
                    holds[source]=holds.get(source,"")+" spatial reader: "+entry["error"]
                elif entry["sketches"]:
                    documents[source]["spatial_points"]=entry
    Require(all(Hash(output/n)==h for n,h in reports.items()),"changed evidence during indexing")
    return dict(config=digest(settings),state="held" if holds else "research",documents=documents,
        reports=reports,holds=holds,revision=settings["revision"],snapshot=settings["snapshot"],
        reader={k:v for k,v in (settings.get("assembly_reads") or settings["part_reads"]).items() if k!="assets"},portable_complete=False,native_acceptance="not_established")

def main():
    from SuperviseResearch import Supervise
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for name in ("reader","output","guard"):parser.add_argument("--"+name,type=Path,required=True)
    for name in ("revision","reader-revision","manifest-sha256","snapshot"):parser.add_argument("--"+name,required=True)
    parser.add_argument("--asset",action="append")
    args=parser.parse_args()
    Clean(ROOT,args.revision)
    guard=args.guard.resolve(strict=True)
    status=guard/"Status.json"
    Require(Hash(status)==args.snapshot and not (guard/"Stop.json").exists(),"changed or stopped guard")
    prior=Load(status)
    Require(prior["status"] in ("failed","settled") and prior["pending_capture_batches"]==0 and
        prior["reason"]=="no eligible progress-qualified successor cohort","guard is not settled")
    spec=dict(root=str(args.reader.resolve(strict=True)),revision=args.reader_revision,manifest_sha256=args.manifest_sha256)
    assemblies,parts,errors=plan(spec,args.asset)
    output=args.output.absolute()
    Require(output==output.resolve(),"redirected job")
    settings=dict(revision=args.revision,snapshot=args.snapshot,output=str(output),workers={},
        document_index=dict(requested=sorted(set(args.asset or [])),errors=errors))
    if assemblies:settings["assembly_reads"]=dict(spec,assets=assemblies)
    if parts:settings["part_reads"]=dict(spec,assets=parts)
    config=guard/("Decode-"+digest(settings)+".json")
    if config.exists():
        Require(Load(config)==settings and output.is_dir(),"different decode job")
    else:
        output.mkdir()
        with config.open("x",encoding="utf-8") as stream:json.dump(settings,stream)
    result=Supervise(config)
    Require(result and result["status"]=="settled" and result["config"]==digest(settings),"no owned settlement")
    index=output/"Documents.json"
    Require(Hash(index)==result["workers"]["document_index"]["sha256"],"changed document index")
    print(index)
    return 3 if result["workers"]["document_index"]["state"]=="held" else 0

if __name__=="__main__":
    sys.exit(main())
