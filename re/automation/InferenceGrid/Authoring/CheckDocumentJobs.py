# SPDX-License-Identifier: MIT
"""Offline controller integration exercise. All inputs are synthetic and ephemeral."""
from pathlib import Path
import tempfile,sys,json,os
from copy import deepcopy
from hashlib import sha256

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from Ledger import Ledger
from Records import digest
from InferenceSession import read_session
from InferenceInputs import read_json_input
from InferenceGrid.Authoring.DocumentJobs import DocumentSamples, RestoreParents
from InferenceGrid.Authoring.PackNative import PackNative
from InferenceGrid.Authoring.SubmitSolid import SubmitSolid
from CaptureTools.Catalogue.SolidWorks.PrepareBatch import PrepareBatch


def refuse(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("invalid input admitted")


def packet(root,db,claim):
    session=root/claim["fingerprint"]
    session.mkdir()
    (session/"work").mkdir()
    (session/"inputs").mkdir()
    descriptors={}
    for role, row in claim["snapshot"]["inputs"].items():
        pin=row["sha256"]
        path=f"inputs/{pin}"
        (session/path).write_bytes(db.objects.path(pin).read_bytes())
        descriptors[role]=dict(row,path=path)
    payload=dict(session_version=1, job=claim["job"], inputs=descriptors,
                 dependencies=claim["snapshot"]["dependencies"],fingerprint=claim["fingerprint"],
                 result="result.json",work="work")
    (session/"job.json").write_text(json.dumps(payload))
    data,execution=read_session(session)
    return session,data,execution,read_json_input(session,data["inputs"]["cases"])["samples"]


def synthetic(root,db,claim,pins,reject):
    session,data,execution,samples=packet(root,db,claim)
    job=claim["job"]
    work=session/"work"
    records=dict(source_pins=pins,execution=execution,cases={},bundles={},application="solidworks")
    reports=[]
    artifacts={}
    for index,sample in enumerate(samples):
        case=sample["case"]
        recipe=case["recipe"]
        if recipe==reject:
            reports.append(dict(case=case,native_rejection="synthetic hold"))
            records["cases"][sample["sample"]]=dict(case=case,native_verified=False)
            continue
        name=recipe+"-solidworks-baseline-a.SLDPRT"
        raw=("synthetic "+recipe).encode()
        archive=work/name
        archive.write_bytes(raw)
        cfg=sha256((json.dumps(case,sort_keys=True)+"\n").encode()).hexdigest()
        row=dict(file=name,size_bytes=len(raw),sha256=sha256(raw).hexdigest(),save_errors=0,save_warnings=0)
        report=dict(application="solidworks",case=case,verification_mode="fresh_process",
                    configuration_sha256=cfg,measurements={"configured_case":case},
                    receipt=dict(recipe_id=recipe,errors=0,configuration_sha256=cfg,native_files=[row]),
                    archives=[dict(row,path=str(archive))])
        bundle,manifest=PackNative(work,report,f"Samples{index}.zip")
        archive.unlink()
        report["archives"][0]["path"]="unavailable-original-path"
        reports.append(report)
        role=f"bundle.{index}"
        records["cases"][sample["sample"]]=dict(case=case,native_verified=True,
            verification_mode="fresh_process",bundle_artifact=role,archives=manifest)
        records["bundles"][role]=manifest
        artifacts[role]=bundle
    publish(db,session,claim,records,reports,artifacts)


def publish(db,session,claim,records,reports,artifacts):
    job=claim["job"]
    work=session/"work"
    artifacts["report"]=work/"NativeReport.json"
    artifacts["report"].write_text(json.dumps({"cases":reports}))
    declared={k:dict(path=p.name,sha256=sha256(p.read_bytes()).hexdigest(),
                     size_bytes=p.stat().st_size) for k,p in artifacts.items()}
    result=dict(session_version=1,receipt=dict(job_id=job["id"],kind=job["kind"],exit_status=0,
        orphan=False,signal=None,stop_reason=None),error=None,
        result=dict(outcome="completed",reason="synthetic transport only",records=records,artifacts=declared))
    db.finish(job["id"],claim["lease_token"],"completed",session/"result.json",
              "synthetic transport only",output_root=work,result_record=result)


def check(root,reject=None):
    docs=[{"recipe":k+"-demonstrator"} for k in ("assembly","drawing")]
    from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
    request=root/"Request.json"
    request.write_text(json.dumps(dict(schema_version=2,document_demonstrators=["assembly","drawing"])))
    catalogues={"solidworks":{"features":{}, "catalogue_sha256":"a"*64}}
    plan=BuildAuthorPlan(catalogues,"a"*40,request)
    assert plan["samples"]==DocumentSamples(docs)
    for mode in ("holdout","qualification"):
        refuse(lambda: BuildAuthorPlan(catalogues,"a"*40,request,mode))
    refuse(lambda: BuildAuthorPlan(catalogues,"a"*40,request,"discovery","three-values"))
    plan["solidworks_batch_size"]=3
    (root/"SolidWorksHost.json").write_text(json.dumps({"verification_mode":"fresh_process"}))
    with Ledger(root/"Store",create=True) as db:
        db.resource("solidworks",available=True,capacity=1)
    subs=SubmitSolid(root,plan,"solidworks")
    assert len(subs)==5 and SubmitSolid(root,plan,"solidworks")==subs
    pins=[dict(path="offline",sha256="b"*64)]
    with Ledger(root/"Store") as db:
        first=db.claim("fixture")
        assert not first["job"]["depends_on"]
        synthetic(root,db,first,pins,reject)
    assert SubmitSolid(root,plan,"solidworks")==subs
    from SolidworksCatalogueChunk import prepare_gate, ENVIRONMENT
    gate=root/"Gate.json"
    previous=os.environ.get(ENVIRONMENT)
    try:
        # Keep all native work offline. The gate only sees synthetic controller states.
        gate.write_text(json.dumps({"store":str(root/"Store"),"case_limit":5}))
        os.environ[ENVIRONMENT]=str(gate)
        prepare_gate(root/"Store",subs,document_stages=True)
        picked=json.loads(gate.read_bytes())["cases"]
        expected=[key for key,selection in plan["samples"].items()
                  if not reject or selection["case"]["recipe"] not in (reject,"assembly-demonstrator")]
        assert sorted(picked)==sorted(expected),(picked,expected)
    finally:
        if previous is None:os.environ.pop(ENVIRONMENT,None)
        else:os.environ[ENVIRONMENT]=previous
    ready=[]
    linked=False
    with Ledger(root/"Store") as db:
        for i in range(10):
            claim=db.claim("fixture")
            job=claim["job"]
            if job is None:break
            if job["kind"]=="capture.catalogue.solidworks.batch":
                session,data,execution,samples=packet(root,db,claim)
                refuse(lambda: RestoreParents(session,data,samples,[]))
                swapped=deepcopy(data)
                swapped["inputs"]["part.0"]=swapped["inputs"]["part.1"]
                refuse(lambda: RestoreParents(session,swapped,samples,pins))
                for role in ("parent.0","report.0","part.0"):
                    path=session/data["inputs"][role]["path"]
                    original=path.read_bytes()
                    path.write_bytes(original+b"!")
                    refuse(lambda: RestoreParents(session,data,samples,pins))
                    path.write_bytes(original)
                sources=RestoreParents(session,data,samples,pins)
                batch=PrepareBatch([s["case"] for s in samples],root/f"Prepared{i}",PrerequisiteFiles=sources)
                ready.append(batch["cases"][0]["document_kind"])
                if ready[-1]=="assembly":
                    from CaptureTools.Catalogue.SolidWorks.CheckDocumentContract import readback
                    configured=batch["cases"][0]
                    observed=readback(configured)
                    rows=[]
                    for name in observed["reopened_files"]:
                        path=session/"work"/name
                        raw=("synthetic "+name).encode()
                        path.write_bytes(raw)
                        rows.append(dict(file=name,path=str(path),sha256=sha256(raw).hexdigest(),
                                         size_bytes=len(raw),save_errors=0,save_warnings=0))
                    bundle,manifest=PackNative(session/"work",{"archives":rows},"Assembly.zip")
                    case=samples[0]["case"]
                    report=dict(case=case,verification_mode="fresh_process",
                                measurements=dict(configured_case=configured,observations=observed))
                    proof=dict(case=case,native_verified=True,verification_mode="fresh_process",
                               bundle_artifact="bundle.0",archives=manifest)
                    records=dict(source_pins=pins,execution=execution,application="solidworks",
                                 cases={samples[0]["sample"]:proof},bundles={"bundle.0":manifest})
                    publish(db,session,claim,records,[report],{"bundle.0":bundle})
                    continue
            elif "assembly.report" in claim["snapshot"]["inputs"]:
                from InferenceGrid.Authoring.AssemblyInputs import AssemblyInputs
                session,data,_,_=packet(root,db,claim)
                different=deepcopy(data)
                different["inputs"]["native.report"]["binding"]["artifact"]="bundle.0"
                refuse(lambda:AssemblyInputs(session,different))
                swapped=deepcopy(data)
                swapped["inputs"]["part.0"]=swapped["inputs"]["part.1"]
                refuse(lambda: AssemblyInputs(session,swapped))
                path=session/data["inputs"]["assembly.report"]["path"]
                original=path.read_bytes()
                path.write_bytes(original+b"!")
                refuse(lambda: AssemblyInputs(session,data))
                path.write_bytes(original)
                files,parts,reads=AssemblyInputs(session,data)
                assert files.keys()==reads.keys() and len(files)==4 and len(parts)==3
                for name,row in reads.items():
                    recipe="extrude-thin" if "edit-first_component" in name else "P03"
                    assert parts[row["components"][0]["sha256"]].read_bytes()==("synthetic "+recipe).encode()
                linked=True
            db.finish(job["id"],claim["lease_token"],"rejected",root/"unused",
                      "offline fixture stops before execution",result_record={"fixture_only":True})
    assert linked == (reject is None)
    assert sorted(ready)==(["drawing"] if reject else ["assembly","drawing"]),ready
    print("prepared",ready)


def check_contrasts(root, mode):
    from InferenceGrid.Authoring.AuthorOutcome import AuthorOutcome
    from InferenceGrid.Authoring.EditContrasts import RULE
    samples = {}
    for value in (1,2,3):
        case = dict(recipe="P03", parameters={"depth_mm":value})
        samples["solidworks:"+digest(case)[:16]] = dict(application="solidworks",case=case)
    plan = dict(samples=samples, mode=mode, source_revision="a"*40, solidworks_batch_version=1,
                solidworks_batch_size=3, inputs_sha256=digest([mode,samples]),
                features={"solidworks":{"fixture":dict(status="planned",samples=list(samples))}})
    with Ledger(root/"Store",create=True) as db:
        db.resource("solidworks",available=True,capacity=1)
    subs = SubmitSolid(root,plan,"solidworks")
    with Ledger(root/"Store") as db:
        synthetic(root,db,db.claim("fixture"),[dict(path="offline",sha256="b"*64)],None)
        for _ in range(3):
            claim=db.claim("fixture")
            job=claim["job"]
            assert (job["rule_version"]==RULE) == (mode=="discovery")
            key=next(s["samples"][0] for s in subs if s["decode"]==job["id"])
            index=sorted(samples).index(key)
            session=root/claim["fingerprint"]
            (session/"work").mkdir(parents=True)
            probe=["depth_mm","float64le","metres"]
            hits=[dict(timeline_index=2,offset=offset,parameter=probe[0],
                       encoding=probe[1],transform=probe[2]) for offset in ((8,16,24),(8,16),(8,))[index]]
            row=dict(recipe="P03",sources={role:digest([key,role]) for role in
                     ("baseline-a","baseline-b","units-inch","edit-depth_mm-1")},
                     status="needs_independent_counterexample",numeric_matches=hits,
                     probes=[probe],layouts={"2":digest("fixture")})
            records=dict(status="decode_unresolved",edit_differentials=[row],
                         execution=dict(rule_version=job["rule_version"],tool_version=job["tool_version"],
                                        fingerprint=claim["fingerprint"]))
            publish(db,session,claim,records,[],{})
    outcome=AuthorOutcome(root,plan,subs,[])
    assert outcome["status"]=="coverage_incomplete" and not outcome["portable_complete"]
    if mode=="discovery":
        group,=outcome["edit_contrasts"]
        assert group["steps"]==[dict(sample=sorted(samples)[2],excluded=[(2,16),(2,24)])]
        assert group["remaining"]==[(2,8)] and not group["qualified"]
        assert group["next_action"]=="independent_validation_required"
    else:
        assert "edit_contrasts" not in outcome


if __name__=="__main__":
    for mode in ("discovery","qualification","holdout"):
        with tempfile.TemporaryDirectory() as folder:check_contrasts(Path(folder).resolve(),mode)
    for failure in (None,"extrude-thin"):
        with tempfile.TemporaryDirectory() as folder:check(Path(folder).resolve(),failure)
