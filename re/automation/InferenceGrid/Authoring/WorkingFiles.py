# SPDX-License-Identifier: MIT
"""Offline working-file intake. Keep individual failures separate from batch failures."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def Hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def LinkProjection(label,projected,documents,output,run,report,errors):
    if projected:
        report[label+"_projection"]=projected
        if projected["status"]=="held":
            errors[label+" projection"]=projected.get("reason","no working "+label+" matched the qualified scope")
        if projected.get("artifact"):
            raw=(run/projected["artifact"]).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=projected["sha256"]:
                errors[label+" projection"]=label+" projection changed during attachment"
            else:
                targets=json.loads(raw)["sources"]
                for doc in documents.values():
                    rows=[r for r in targets.get(doc["sha256"],[]) if r["path"]==doc["source"]]
                    if not rows:
                        continue
                    folder=output/doc["directory"]
                    if (not doc["strict"] or Hash(Path(doc["source"]))!=doc["sha256"]
                            or Hash(folder/"document.json")!=doc["document"]
                            or any(r["document"]!=doc["document"] for r in rows)):
                        errors[doc["source"]]=label+" source binding changed"
                        continue
                    doc[label+"_projection"]=dict(rows=rows,artifact=projected["artifact"],sha256=projected["sha256"])
                    Save(folder/"receipt.json",doc)
                    for row in rows:
                        if row["status"]=="held":
                            errors[doc["source"]]=", ".join(filter(None,[errors.get(doc["source"]),row["reason"]]))


def LinkModels(documents,models,output,run,errors):
    for doc in documents.values():
        pin=doc["sha256"]
        row=models["targets"].get(pin)
        if not row:
            continue
        try:
            folder=output/doc["directory"]
            if (not doc["strict"] or Hash(Path(doc["source"]))!=pin
                    or Hash(folder/"document.json")!=doc["document"]):
                raise ValueError("hole model source changed")
            if row["status"]=="research_model" and (row["source"]!=pin or doc["hole_owners"]!=[row["owner"]]):
                raise ValueError("hole model owner differs")
            if "artifact" in row and (row["artifact"]!="HoleResearchModel-"+pin+".json"
                    or Hash(run/row["artifact"])!=row["sha256"]):
                raise ValueError("hole model artifact changed")
            Save(folder/"receipt.json",dict(doc,hole_model=row))
            doc["hole_model"]=row
        except (OSError,ValueError,KeyError,TypeError) as exc:
            errors[doc["source"]]=str(exc)[:280]


def ReadOne(source, search, target, strict, expected, resolve=True):
    sys.path.insert(0, str(Path.cwd() / "src"))
    from convert.adapters.solidworks.Core.Adapter import SldprtAdapter
    from convert.adapters.base import ReadOptions
    options = ReadOptions(strict=strict, include_brep=False, include_tessellation=False,
                          values={"component_search_root": str(search), "resolve_components": resolve,
                                  "discover_companions": False})
    doc = SldprtAdapter().read(source, options)
    if doc.source.sha256 != expected or Hash(source) != expected:
        raise ValueError("input changed during decoding")
    findings = [dict(code=d.code, message=d.message, severity=d.severity.value) for d in doc.diagnostics]
    components=[]
    if doc.assembly:
        for item in doc.assembly.definitions:
            if item.id==doc.assembly.root_definition_id:
                continue
            if item.document_id and item.source_sha256:
                components.append(dict(definition=item.id,document_id=item.document_id,
                    configuration=item.configuration_name,path=item.source_path,sha256=item.source_sha256))
            else:
                findings.append(dict(code="missing_component", message=item.source_path, severity="warning"))
    owners = [step.id for step in doc.feature_timeline if step.attributes.get("native_type")=="Fillet"] if strict and source.suffix.lower()==".sldprt" else []
    sweeps=[s.id for s in doc.feature_timeline if s.attributes.get("native_type")=="Revolve"] if strict and source.suffix.lower()==".sldprt" else []
    holes=[]
    hole_ends={}
    hole_supports={}
    hole_placements={}
    hole_diameters={}
    if strict and source.suffix.lower()==".sldprt":
        from interchange.history import HoleFeature
        holes=[s.id for s in doc.feature_timeline if s.attributes.get("native_type")=="Cut" and not s.suppressed
               and (isinstance(s.definition,HoleFeature) or getattr(s.definition,"object_data",{}).get("native_class")=="moSketchHole")]
    recovered=[]
    properties=None
    profile=doc.metadata.get("solidworks.part_text_properties",{})
    if (strict and source.suffix.lower()==".sldprt" and profile.get("status")=="complete"
            and profile.get("profile")=="compatible_literal_text"):
        sys.path.append(str(Path(__file__).parent))
        try:
            from Independent.WorkingProperties import LiteralProperties
            properties=LiteralProperties(doc,source,expected)
        except (ValueError,TypeError,SyntaxError,KeyError,OSError,ImportError,AttributeError) as exc:
            properties=dict(status="held",reason=str(exc)[:240])
            findings.append(dict(code="literal_scope_comparison_held",message=str(exc)[:240],severity="warning"))
    if strict and source.suffix.lower()==".sldprt" and doc.metadata.get("solidworks.part_text_properties",{}).get("status")=="unsupported":
        sys.path.append(str(Path(__file__).parent))
        from Independent.WorkingProperties import Properties, AttachScopes
        try:
            properties=Properties(doc,source,expected)
        except (ValueError,TypeError,SyntaxError,KeyError,OSError) as exc:
            properties=dict(status="held",reason=str(exc)[:240])
        else:
            try:
                doc=AttachScopes(doc,properties)
                properties["attached"]=True
                if (properties["status"]=="decoded_empty_scopes" and properties["source"]==expected
                        and properties["manager"]=="empty_key_zero_file_and_cut_list"):
                    matches=[d for d in findings if d["code"]=="solidworks.part_text_properties_unavailable"
                             and d["severity"]=="info" and d["message"]=="part properties require an empty compatible native manager"]
                    if len(matches)==1:
                        recovered.append(dict(matches[0],resolution="property_read",source=expected))
                        findings.remove(matches[0])
            except (ValueError,TypeError,KeyError) as exc:
                properties.update(attached=False,attachment_hold=str(exc)[:240])
                findings.append(dict(code="property_attachment_held",message=str(exc)[:240],severity="warning"))
    cut=None
    if strict and any(s.attributes.get("family_code")==458 and s.attributes.get("operation_code")==2
                      for s in doc.feature_timeline):
        sys.path.insert(0,str(Path(__file__).parent))
        try:
            from Independent.CutTermination import decode
            raw=source.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=expected:
                raise ValueError("working cut input changed")
            cut=decode(raw)
        except (ValueError,TypeError,KeyError,ImportError,OSError) as exc:
            cut=dict(status="held",reason=str(exc)[:240])
    planes=[]
    merges=[]
    offset_switches=[]
    tangent_switches=[]
    fillet_radii={}
    midplane_extents={}
    plane_extents={}
    directed_depths={}
    directions=[]
    mirror=None
    if strict and source.suffix.lower()==".sldprt":
        here=Path(__file__).resolve().parent
        sys.path[:0]=[str(here/"Independent"),str(here),str(here.parents[1])]
        if any(s.attributes.get("start_condition")=="offset" for s in doc.feature_timeline):
            try:
                from WorkingOffset import Project as Offset
                offset_switches=Offset(doc,source,expected)
            except (ValueError,TypeError,KeyError,ImportError,OSError) as exc:
                offset_switches=[dict(status="held",reason=str(exc)[:240])]
        for step in doc.feature_timeline:
            attrs=step.attributes
            if step.id in holes:
                try:
                    from SketchHoleWorldPlacement import Project as HolePlacement
                    hole_placements[step.id]=HolePlacement(source,expected,attrs["native_object_id"])
                except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,IndexError,AttributeError) as exc:
                    hole_placements[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
                try:
                    from SketchHoleDiameterSpec import Project as HoleDiameter
                    diameter=HoleDiameter(source,expected,attrs["native_object_id"])
                    if diameter["status"]=="provisional" and (diameter["fields"]["owner"]!=step.id
                            or diameter["fields"]["profile"]!=step.sketch_id):
                        raise ValueError("working sketch-hole diameter owner differs")
                    hole_diameters[step.id]=diameter
                except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,IndexError,AttributeError) as exc:
                    hole_diameters[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
                try:
                    from HoleTypedSupport import Extract as ReadSupport
                    support=ReadSupport(source.read_bytes())
                    if (support["source"]!=expected or Hash(source)!=expected or support["hole"]!=step.id
                            or support["sketch"]!=step.sketch_id):
                        raise ValueError("working sketch-hole support differs")
                    hole_supports[step.id]=support
                except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,IndexError,AttributeError) as exc:
                    hole_supports[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
                try:
                    from SketchHoleGraphOwner import Project as HoleDepth
                    ending=HoleDepth(source,expected,attrs["native_object_id"])
                    hole_ends[step.id]=ending
                except (ValueError,TypeError,KeyError,ImportError,OSError) as exc:
                    hole_ends[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
            if attrs.get("native_type")=="Fillet":
                try:
                    from FilletTangentPropagation import Project as Tangent
                    tangent=Tangent(source,expected,attrs["native_object_id"])
                    tangent_switches.append(tangent)
                except (ValueError,TypeError,KeyError,ImportError,OSError) as exc:
                    tangent_switches.append(dict(status="held",reason=str(exc)[:240],owner=step.id))
                    tangent={}
                if not step.suppressed:
                    try:
                        from FilletRadiusOwner import Project as ReadRadius
                        radius=ReadRadius(source,expected,attrs["native_object_id"])
                        if radius["status"]=="provisional_radius":
                            fields=radius["fields"]
                            switch=tangent["fields"]["tangent_propagation"]
                            if (fields["owner_name"]!=step.name or fields["owner_id"]!=attrs["native_object_id"]
                                    or any(switch[k]!=v for k,v in fields["tangent_propagation"].items())):
                                raise ValueError("fillet radius and tangent owners differ")
                        fillet_radii[step.id]=radius
                    except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,IndexError,AttributeError) as exc:
                        fillet_radii[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
            if (attrs.get("family_code"),attrs.get("operation_code"))!=(320,0):
                continue
            try:
                from BossMergeResult import Project as Merge
                merges.append(Merge(source,expected,attrs["native_object_id"]))
            except (ValueError,TypeError,KeyError,ImportError,OSError) as exc:
                merges.append(dict(status="held",reason=str(exc)[:240],owner=step.id))
            try:
                from BossDirectionState import Project as Direction
                state=Direction(source,expected,attrs["native_object_id"])
                directions.append(state)
            except (ValueError,TypeError,KeyError,ImportError,OSError) as exc:
                directions.append(dict(status="held",reason=str(exc)[:240],owner=step.id))
                state={}
            if state.get("fields",{}).get("both_directions") and not step.suppressed:
                try:
                    from BossTwoDirectionDepth import Project as ReadDepths
                    pair=ReadDepths(source,expected,attrs["native_object_id"])
                    if pair["status"]=="provisional":
                        values=pair["fields"]
                        if (values["owner_name"]!=step.name or values["profile_id"]!=attrs["profile_native_id"]
                                or any(state["fields"][k]!=v for k,v in values["direction"].items())):
                            raise ValueError("two-direction profile or end owner differs")
                    directed_depths[step.id]=pair
                except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,AttributeError,IndexError) as exc:
                    directed_depths[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
            if attrs.get("termination_code")==6 and not step.suppressed:
                try:
                    from BossMidplaneDepth import Project as Midplane
                    extent=Midplane(source,expected,attrs["native_object_id"])
                    if extent["status"]=="provisional":
                        fields=extent["fields"]
                        if (fields["owner_name"]!=step.name or fields["profile_id"]!=attrs["profile_native_id"]
                                or fields["total_depth"]["millimetres"]!=attrs["length_mm"]
                                or fields["reverse_direction"] is not state["fields"]["reverse_direction"]
                                or state["fields"]["symmetric"] is not True):
                            raise ValueError("midplane depth or direction differs from the feature")
                    midplane_extents[step.id]=extent
                except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,IndexError,AttributeError) as exc:
                    midplane_extents[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
            if attrs.get("termination_code")==4:
                try:
                    from UpToPlaneEnd import Project
                    reference=Project(source,expected,attrs["native_object_id"])
                    planes.append(reference)
                except (ValueError,TypeError,KeyError,ImportError,OSError) as exc:
                    planes.append(dict(status="held",reason=str(exc)[:240],owner=step.id))
                    continue
                if reference["status"]=="provisional_reference" and not step.suppressed:
                    try:
                        from UpToPlaneExtent import Project as PlaneExtent
                        extent=PlaneExtent(source,expected,attrs["native_object_id"])
                        if extent["status"]=="provisional_extent":
                            fields=extent["fields"]
                            if (fields["owner_name"]!=step.name or fields["profile_id"]!=attrs["profile_native_id"]
                                    or fields["depth_m"] is not None
                                    or any(fields[k]!=v for k,v in reference["fields"].items())):
                                raise ValueError("plane extent does not match the end reference")
                        plane_extents[step.id]=extent
                    except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,IndexError,AttributeError) as exc:
                        plane_extents[step.id]=dict(status="held",reason=str(exc)[:240],publication=False)
        if any(s.attributes.get("native_type")=="Mirror" for s in doc.feature_timeline):
            try:
                from InferenceGrid.Authoring.Mirror.Decode import Decode
                fields=Decode(source.read_bytes())
                if fields["source"]!=expected or Hash(source)!=expected:
                    raise ValueError("mirror input changed")
                mirror=dict(status="source_only",fields=fields,native_acceptance="not_established")
            except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError) as exc:
                mirror=dict(status="held",reason=str(exc)[:240])
    thin_extents={}
    if strict and any(type(step.definition).__name__=="ThinExtrude" for step in doc.feature_timeline):
        from ThinBossWallExtent import Attach as BindThin
        doc,thin_extents=BindThin(doc,source,expected)
        for owner,pair in thin_extents.items():
            if pair["status"]=="held":
                findings.append(dict(code="thin_extent_held",message=owner+" "+pair["reason"],severity="warning"))
    if fillet_radii:
        from FilletRadiusOwner import BindWorking as BindRadius
        doc=BindRadius(doc,fillet_radii)
    if directed_depths or plane_extents or midplane_extents or fillet_radii:
        from dataclasses import replace
        from interchange.Core.Common import FreezeMapping
        steps=[]
        for step in doc.feature_timeline:
            for key,records,status in (("solidworks.research_two_direction",directed_depths,"provisional"),
                                       ("solidworks.research_fillet_radius",fillet_radii,"provisional_radius"),
                                       ("solidworks.research_midplane_extent",midplane_extents,"provisional"),
                                       ("solidworks.research_plane_extent",plane_extents,"provisional_extent")):
                pair=records.get(step.id,{})
                if pair.get("status")==status:
                    if key in step.attributes:
                        raise ValueError("feature evidence already attached")
                    step=replace(step,attributes=FreezeMapping({**step.attributes,key:pair}))
            steps.append(step)
        doc=replace(doc,feature_timeline=tuple(steps))
    bound_holes={}
    if hole_ends:
        from WorkingHoleFields import Attach as BindHoles
        doc,bound_holes=BindHoles(doc,hole_ends,hole_diameters,hole_supports,hole_placements)
    if Hash(source)!=expected:
        raise ValueError("working source changed during decode")
    target.write_text(doc.to_json(indent=None),encoding="utf-8")
    typed = []
    scalar_hold = None
    relationships = {}
    if strict and source.suffix.lower() == ".sldprt":
        try:
            sys.path.insert(0, str(Path(__file__).parent / "Independent"))
            from TypedScalars import TypedScalars
            typed = TypedScalars(doc)
        except (ImportError, ValueError, TypeError, AttributeError) as exc:
            scalar_hold = str(exc)[:240]
        from WorkingRelationships import report as RelationshipReport
        relationships = RelationshipReport(doc, source, expected)
        if relationships and Hash(source) != expected:
            raise ValueError("working source changed during relationship comparison")
    print(json.dumps({**({"relationships":relationships} if relationships else {}),"typed_scalars":typed,"scalar_hold":scalar_hold,"fillet_radii":fillet_radii,"midplane_extents":midplane_extents,"plane_extents":plane_extents,"thin_extents":thin_extents,"directed_depths":directed_depths,"recovered_diagnostics":recovered,"bound_holes":bound_holes,"offset_switches":offset_switches,"tangent_switches":tangent_switches,"directions":directions,"merge_results":merges,"mirror":mirror,"end_planes":planes,"cut_read":cut,"components":components,"property_read":properties,"diagnostics":len(findings),"findings":findings,"fillet_owners":owners,"revolve_owners":sweeps,"hole_owners":holes,"hole_ends":hole_ends,"hole_supports":hole_supports,"hole_placements":hole_placements,"hole_diameters":hole_diameters}))


def Save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def LearnBatch(spec, documents, home):
    sources={}
    for key,entry in documents.items():
        if entry["strict"] and Path(key).suffix.lower()==".sldprt":
            sources.setdefault(entry["sha256"],key)
    if not sources:
        return {}
    script=Path(__file__).parent/"Independent/LearnWorking.py"
    payload=[spec,[(source,pin) for pin,source in sources.items()],str(home/"Rules")]
    try:
        proc=subprocess.run([sys.executable,"-I","-B",script,"--batch"],input=json.dumps(payload).encode(),
                            capture_output=True,timeout=1800)
        if proc.returncode:
            lines=proc.stderr.decode(errors="replace").strip().splitlines()
            raise ValueError(lines[-1][:500] if lines else "batch learner failed")
        rows=json.loads(proc.stdout)
        if not isinstance(rows,dict) or set(rows)!=set(sources):
            raise ValueError("working batch roster changed")
        return rows
    except (ValueError,OSError,subprocess.TimeoutExpired) as exc:
        return {pin:dict(held=str(exc)[:500]) for pin in sources}


def LearnFields(spec, source, pin, rows, folder, entry):
    row=rows[pin]
    if "held" in row:
        if "proposal" in row:
            candidate=row["proposal"]
            if (candidate["source"]!=pin or Hash(source)!=pin or candidate["status"]!="held"
                    or candidate["publication"] is not False or candidate["registry_admission"] is not False
                    or candidate["native_acceptance"]!="not_established" or candidate["reason"]!=row["held"]
                    or candidate["baseline"]!=spec["baseline"] or candidate["assumed_build"]!=spec["build"]
                    or candidate["validation_sha256"]!=spec["validation_sha256"] or "projection" in row):
                raise ValueError("unverified scalar proposal binding changed")
            target=folder/"ScalarProposal.json"
            Save(target,dict(candidate,document=entry["document"]))
            entry["scalar_proposal"]=dict(status="held",artifact=target.name,sha256=Hash(target),
                                          slot=candidate["slot"],reason=row["held"],fields=sorted(candidate["fields"]))
        raise ValueError(row["held"])
    result=row["projection"]
    if result["source"]!=pin or Hash(source)!=pin or result["validation_sha256"]!=spec["validation_sha256"]:
        raise ValueError("learned source or qualification changed")
    if result["slot"]=="hole-simple":
        scalar=result["fields"]["diameter_m"]
        owner=scalar["owner"]
        saved=entry.get("hole_diameters",{}).get(owner,{})
        if saved.get("status")=="provisional":
            fields=saved["fields"]
            proof=fields["provenance"]
            if (saved["source"]!=pin or fields["owner"]!=owner or scalar["unit"]!="m"
                    or fields["diameter_m"]!=scalar["value"] or proof["stream"]!=scalar["stream"]
                    or proof["offset"] not in scalar["offsets"]):
                raise ValueError("learned diameter conflicts with the owned radial parameter")
            result=dict(result,diameter_owner=proof)
    Save(folder/"Fields.json",result)
    return result


def BindHeld(run, learning, reader, expected):
    challenge = run / "Challenges.json"
    pin = Hash(challenge)
    if pin != expected:
        raise ValueError("held challenge no longer current")
    script = Path(__file__).parent / "Independent/RunHeldBindings.py"
    request = dict(challenge=str(challenge.resolve(strict=True)), challenge_sha256=pin,
                   cut_owner=learning["cut_owner"], reader=reader)
    result = subprocess.run([sys.executable,"-I","-B",script],input=json.dumps(request).encode(),
                            capture_output=True,timeout=600)
    if result.returncode:
        lines = result.stderr.decode(errors="replace").strip().splitlines()
        raise ValueError(lines[-1] if lines else "held binding process failed")
    bound = json.loads(result.stdout)
    if Hash(challenge) != pin or bound.get("capture_authorized") is not False:
        raise ValueError("held challenge or binding changed")
    transition_files = {}
    for cohort, transition in sorted(bound.get("cohorts",{}).items()):
        name = hashlib.sha256(cohort.encode("utf-8")).hexdigest()
        path = run / ("HeldTransition-"+name+".json")
        if path.is_symlink():
            raise ValueError("held transition destination redirected")
        if path.exists():
            if json.loads(path.read_bytes()) != transition:
                raise ValueError("existing held transition changed")
        else:
            with path.open("x",encoding="utf-8") as stream:
                json.dump(transition,stream,sort_keys=True,allow_nan=False)
                stream.write("\n")
        transition_files[cohort] = dict(path=str(path),sha256=Hash(path))
    bound["transition_files"] = transition_files
    Save(run / "HeldBindings.json",bound)
    return dict(path=str(run / "HeldBindings.json"),sha256=Hash(run / "HeldBindings.json"),
                transitions=transition_files,status=bound["status"],capture_authorized=False)


def CheckedReader(reader):
    sdk = Path(reader["root"]).resolve(strict=True)
    revision = subprocess.check_output(["git","rev-parse","HEAD"], cwd=sdk, encoding="utf-8").strip()
    if revision != reader["revision"] or subprocess.check_output(["git","status","--porcelain","--","src"], cwd=sdk, encoding="utf-8"):
        raise ValueError("reader checkout changed")
    return sdk, revision


def Run(inputs, run, reader, learning=None, libraries=(), runner_revision=None,guard=None,snapshot=None,defer_publication=False):
    sdk, revision = CheckedReader(reader)
    catalogue = None
    if "scalar_catalogue" in reader:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from Independent.MatchScalars import MatchScalars
        from Independent.ScalarExposure import CheckHistory
        raw = Path(reader["scalar_catalogue"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != reader["scalar_catalogue_sha256"]:
            raise ValueError("scalar catalogue changed")
        catalogue = json.loads(raw)
        MatchScalars([], catalogue, "0"*64, revision)
    files, errors = {}, {}
    for value in inputs:
        path = Path(value)
        if path.is_file():
            files[path] = path.parent
        elif path.is_dir():
            for child in path.rglob("*"):
                if child.is_file() and not child.is_symlink() and child.suffix.lower() in (".sldprt",".sldasm",".slddrw"):
                    files[child] = path
        else:
            errors[str(path)] = "missing input"
    if not files and not errors:
        errors["input"] = "no SOLIDWORKS files found"
    output = run / "Output"
    output.mkdir(exist_ok=True)
    index = output / "Documents.json"
    documents = {}
    requests = {}
    report = dict(documents=documents, holds=errors, reader=reader, state="running",
                  portable_complete=False, native_acceptance="not_established")
    Save(index, report)
    from WorkingComponents import Enqueue,Reconcile
    expected={}
    queue=sorted(files.items(),key=lambda pair:pair[0].suffix.lower()==".sldasm")
    for number,(path,search) in enumerate(queue,1):
        key = str(path)
        print(f"[{number}/{len(files)}] {key}", flush=True)
        try:
            if path.suffix.lower() not in (".sldprt",".sldasm"):
                raise ValueError("unsupported document type")
            pin = Hash(path)
            if path in expected and expected[path]!=pin:
                raise ValueError("assembly component changed before read")
            folder = output / hashlib.sha256(key.encode()).hexdigest()
            folder.mkdir(exist_ok=True)
            receipt = folder / "receipt.json"
            target = folder / "document.json"
            binding=None
            recovered=None
            if runner_revision and path.suffix.lower()==".sldprt":
                from WorkingResume import Recover,Seal
                binding=dict(source=key,sha256=pin,reader=reader,runner=runner_revision,
                             search=str(search) if search else None)
                recovered=Recover(folder,binding,Hash)
            failures = []
            for strict in (True, False):
                if recovered is not None:
                    metadata=recovered
                else:
                    temp = folder / "reading.tmp"
                    try:
                        result = subprocess.run([sys.executable,"-I","-X","utf8","-B",Path(__file__).resolve(),path,search or folder,temp,
                                                 str(int(strict)),pin,str(int(search is not None))], cwd=sdk, capture_output=True,
                                                 encoding="utf-8", errors="replace", timeout=600)
                    except subprocess.TimeoutExpired:
                        raise ValueError("reader timeout")
                    if result.returncode:
                        failures.append(result.stderr.strip()[-700:] or "reader failed")
                        continue
                    metadata = json.loads(result.stdout)
                    temp.replace(target)
                    if strict and binding:
                        Seal(folder,binding,metadata,Save,Hash)
                entry = dict(source=key, sha256=pin, revision=revision, document=Hash(target),
                             directory=folder.name, strict=strict, read_reused=recovered is not None, errors=failures, portable_complete=False,
                             native_acceptance="not_established", **metadata)
                if catalogue is not None and strict and path.suffix.lower() == ".sldprt":
                    try:
                        if entry.get("scalar_hold") or "typed_scalars" not in entry:
                            raise ValueError(entry.get("scalar_hold") or "typed evidence unavailable")
                        CheckHistory(reader["scalar_catalogue"], catalogue)
                        candidates = MatchScalars(entry["typed_scalars"], catalogue, pin, revision)
                        entry["scalar_projection"] = dict(status="research_candidates" if candidates else "unmatched",
                            candidates=candidates, catalogue_sha256=reader["scalar_catalogue_sha256"],
                            native_acceptance="not_established")
                    except (ValueError, KeyError, TypeError) as exc:
                        entry["scalar_projection"] = dict(status="held", reason=str(exc)[:240])
                if path.suffix.lower()==".sldasm":
                    from WorkingAssemblyPlacement import Annotate
                    Annotate(entry,folder,reader)
                    placement=entry["assembly_placement"]
                    if placement["status"]=="held":
                        entry["findings"].append(dict(code="assembly_placement_held",message=placement["reason"],severity="warning"))
                        entry["diagnostics"]=len(entry["findings"])
                Enqueue(entry,search or folder,files,queue,expected,Hash)
                if strict and entry.get("components"):
                    from WorkingLibraries import Inspect
                    Inspect(entry,reader)
                if libraries and strict and path.suffix.lower()==".sldasm" and any(
                        finding["code"]=="missing_component" for finding in entry["findings"]):
                    from WorkingLibraries import Queue
                    try:
                        Queue(entry,folder,reader,libraries,files,queue,expected,Save,Hash)
                    except (ValueError,KeyError,TypeError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
                        entry["library"]=dict(status="held",reason=str(exc)[:350],linkage="not_established")
                Save(receipt, entry)
                documents[key] = entry
                if entry["findings"]:
                    errors[key] = ", ".join(sorted({d["code"] for d in entry["findings"]}))
                if failures:
                    errors[key] = "partial read only: " + failures[0]
                break
            else:
                errors[key] = " | ".join(failures)
        except (ValueError, KeyError, OSError, RuntimeError) as exc:
            errors[key] = str(exc)
        finally:
            Save(index, report)
    if learning:
        learned=LearnBatch(learning,documents,run.parent.parent)
        for key,entry in documents.items():
            path=Path(key)
            folder=output/entry["directory"]
            target=folder/"document.json"
            pin=entry["sha256"]
            strict=entry["strict"]
            try:
                if Hash(path)!=pin or Hash(target)!=entry["document"]:
                    raise ValueError("working source or document changed before learning")
                properties=entry.get("property_read") or {}
                if learning and properties.get("mass_record"):
                    requests.setdefault("mass_cache",{})[pin]=properties
                if learning and strict and path.suffix.lower() == ".sldprt":
                    try:
                        requests.setdefault("working_timeline",{})[pin]=dict(path=key,document=str(target),
                            document_sha256=entry["document"],revision=revision,revolve_owners=entry["revolve_owners"],hole_owners=entry["hole_owners"])
                        entry["projection"] = LearnFields(learning, path, pin, learned, folder,entry)
                        print(entry["projection"]["learning"], entry["projection"]["slot"], flush=True)
                    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
                        entry["findings"].append(dict(code="learning_held", message=str(exc), severity="warning"))
                        entry["diagnostics"] = len(entry["findings"])
                if learning and learning.get("midplane_owner") and len(entry["revolve_owners"])==1:
                    requests.setdefault("revolve-midplane",[]).append(dict(source=pin,document=entry["document"],
                        feature=entry["revolve_owners"][0],path=str(path.resolve(strict=True)),reason="revolve sweep"))
                if learning and learning.get("radius_owner") and entry["fillet_owners"]:
                    for owner in entry["fillet_owners"]:
                        requests.setdefault("fillet-constant",[]).append(dict(source=pin,document=entry["document"],
                            feature=owner, path=str(path.resolve(strict=True)),reason="structural fillet owner",
                            alternatives=["fillet-constant"]))
                if learning and "plans" in learning:
                    try:
                        from Independent.WorkingExperiments import Build
                        plans = Path(learning["plans"]).read_bytes()
                        if hashlib.sha256(plans).hexdigest() != learning["plans_sha256"]:
                            raise ValueError("experiment plan changed")
                        work = Build(target.read_bytes(),entry,json.loads(plans))
                        work["plans_sha256"] = learning["plans_sha256"]
                        Save(folder / "Experiments.json",work)
                        if strict:
                            from Independent.WorkingCut import CutFindings, IsCut
                            cuts=CutFindings(target.read_bytes(),entry)
                            if entry.get("cut_read"):
                                requests.setdefault("measured_boss",{})[pin]=key
                            if cuts:
                                requests.setdefault("working_cuts",[]).extend(cuts)
                            for proposal in work["proposals"]:
                                if IsCut(proposal["feature"]):
                                    continue
                                recipes = sorted({plan["recipe"] for plan in proposal["planner_candidates"]})
                                if len(recipes) != 1 and proposal["feature"].get("native_type") != "Extrusion":
                                    continue
                                for recipe in recipes:
                                    if len(recipes) > 1 and not recipe.startswith("extrude-"):
                                        continue
                                    if recipe == entry.get("projection", {}).get("slot"):
                                        continue
                                    finding = dict(source=pin, document=entry["document"],
                                                   feature=proposal["feature"], reason=proposal["reason"],
                                                   alternatives=recipes)
                                    if proposal.get("comparison_only"):
                                        finding["comparison_only"]=True
                                    if len(recipes)>1:
                                        finding['working_path']=key
                                    bucket = requests.setdefault(recipe, [])
                                    if finding not in bucket:
                                        bucket.append(finding)
                        entry["experiments"] = dict(groups=len(work["proposals"]),holds=len(work["holds"]),
                                                    capture_authorized=False)
                    except (ValueError, KeyError, TypeError, ImportError, OSError) as exc:
                        entry["findings"].append(dict(code="planning_held",message=str(exc),severity="warning"))
                        entry["diagnostics"] = len(entry["findings"])
                if strict and entry["findings"]:
                    errors[key]=", ".join(sorted({d["code"] for d in entry["findings"]}))
                Save(folder/"receipt.json",entry)
            except (ValueError, KeyError, OSError, RuntimeError) as exc:
                errors[key]=str(exc)
            finally:
                Save(index,report)
    if learning and any(d.get("assembly_placement",{}).get("status")=="source_consistent" for d in documents.values()):
        from WorkingAssemblyPlacement import PlanStates
        try:
            report["assembly_challenge"]=PlanStates(documents,run,runner_revision,Save,Hash,learning.get("assembly_staging_host"))
            controller=report["assembly_challenge"].get("controller")
            if controller and controller["status"]=="held":
                errors["assembly controller"]=controller["reason"]
            if controller and controller.get("reservation",{}).get("status")=="held":
                errors["assembly reservation"]=controller["reservation"]["reason"]
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            errors["assembly challenge"]=str(exc)[:280]
        Save(index,report)
    if learning and learning.get("extrusion_owner") and any(d.get("offset_switches") for d in documents.values()):
        from Independent.WorkingOffsetChallenge import Attach as AttachOffset
        offset=AttachOffset(learning,reader,documents,run,Save,Hash)
        if offset:
            report["offset_challenge"]=offset
            if learning.get("offset_candidates") and offset.get("artifact"):
                from Independent.WorkingOffsetDispatch import Attach as CompareOffset
                comparison=CompareOffset(learning,offset,run,Save,Hash,dispatch=(learning.get("offset_switch_owner") or {}).get("automatic") is True)
                if comparison:
                    report["offset_comparison"]=comparison
                    if comparison["status"]=="held":
                        errors["offset comparison"]=comparison["reason"]
            if offset["status"]=="held":
                errors["offset challenge"]=offset["reason"]
            Save(index,report)
    if learning and (report.get("offset_comparison") or learning.get("offset_validation_owner")):
        comparison=report.get("offset_comparison")
        from Independent.WorkingOffsetValidationDispatch import Attach as QualifyOffset
        qualification=QualifyOffset(learning,comparison,run,Save,Hash,
            dispatch=(learning.get("offset_validation_owner") or {}).get("automatic") is True)
        if qualification:
            report["offset_qualification"]=qualification
            if qualification["status"]=="held":
                errors["offset qualification"]=qualification["reason"]
            elif qualification["status"]=="qualified_typed_switch":
                from Independent.WorkingQualifiedOffset import Attach as ProjectOffset
                projected=ProjectOffset(learning,comparison,qualification,documents,reader,run,Save,Hash)
                LinkProjection("offset",projected,documents,output,run,report,errors)
        Save(index,report)
    if learning and learning.get("radius_owner"):
        from WorkingTangent import Attach,Fixture
        challenge=Attach(learning,reader,documents,run,Save,Hash)
        if challenge:
            report["tangent_challenge"]=challenge
            if learning.get("tangent_candidates") and challenge.get("artifact"):
                from Independent.WorkingTangentDispatch import Attach as CompareTangent
                comparison=CompareTangent(learning,challenge,run,Save,Hash,dispatch=(learning.get("tangent_switch_owner") or {}).get("automatic") is True)
                if comparison:
                    report["tangent_comparison"]=comparison
                    if comparison["status"]=="held":
                        errors["tangent comparison"]=comparison["reason"]
            fixture=report["tangent_fixture"]=Fixture(learning,challenge,run)
            if fixture["status"]=="held":
                errors["tangent fixture"]=fixture.get("reason","fixture held")
            if challenge["status"]=="held":
                errors["tangent challenge"]=challenge.get("reason","no complete disjoint tangent control set")
            Save(index,report)
    if learning and (report.get("tangent_comparison") or learning.get("tangent_validation_owner")
                     or any(doc.get("tangent_switches") for doc in documents.values())):
        from Independent.WorkingTangentValidationDispatch import Attach as QualifyTangent
        validation=QualifyTangent(learning,report.get("tangent_comparison"),run,Save,Hash,
            dispatch=(learning.get("tangent_validation_owner") or {}).get("automatic") is True)
        if validation:
            report["tangent_qualification"]=validation
            if validation["status"]=="held":
                errors["tangent qualification"]=validation["reason"]
        from Independent.WorkingQualifiedTangent import Attach as ProjectTangent
        projected=ProjectTangent(learning,report.get("tangent_comparison"),validation,documents,reader,run,Save,Hash)
        LinkProjection("tangent",projected,documents,output,run,report,errors)
        Save(index,report)
    if learning and "hole_qualification_owner" in learning and any(d.get("hole_owners") for d in documents.values()):
        from WorkingHoleOwners import Bind,LIMITS
        try:
            learning=Bind(learning,guard,snapshot,runner_revision)
        except (KeyError,ValueError,TypeError,OSError,RuntimeError) as exc:
            errors["hole qualification policy"]=str(exc)[:280]
            learning=dict(learning)
            for kind in LIMITS:
                learning.pop("hole_"+kind+"_owner",None)
            learning.pop("hole_qualification_owner",None)
    current_challenge=None
    if requests:
        try:
            script = Path(__file__).parent / "Independent/CompileWorking.py"
            readers={}
            for doc in documents.values():
                if doc["strict"] and doc.get("cut_read"):
                    folder=output/doc["directory"]
                    original=folder/"CutInput.json"
                    Save(original,doc)
                    readers[doc["sha256"]]=dict(receipt=str(original),receipt_sha256=Hash(original),
                        document=str(folder/"document.json"))
            process = subprocess.run([sys.executable, "-I", "-B", script], capture_output=True,
                                     input=json.dumps([dict(learning,working_documents=readers,working_reader=reader,p04_replay_cache=str(run.parent.parent/"Rules"/"P04Replay"),extrusion_intents=str(run.parent.parent/"Rules"/"ExtrusionIntents"),mass_rules=str(run.parent.parent/"Rules"/"Mass")),requests]).encode(), timeout=600)
            if process.returncode:
                raise ValueError(process.stderr.decode(errors="replace")[-500:])
            batch = json.loads(process.stdout)
            Save(run / "Challenges.json", batch)
            current_challenge=Hash(run / "Challenges.json")
            profiles=batch.get("hole_profiles",{})
            calibration=profiles.get("face_calibration")
            if calibration:
                report["face_calibration"]={k:v for k,v in calibration.items() if k!="plan"}
                report["face_calibration"]["controls"]=len(calibration.get("plan",{}).get("cases",[]))
                if calibration["status"]=="held":
                    errors["face calibration"]=calibration["reason"]
            ending=profiles.get("termination_challenge")
            if ending:
                report["hole_termination_challenge"]={k:v for k,v in ending.items() if k not in ("plan","training")}
                if ending["status"]=="held":
                    errors["hole termination challenge"]=ending["reason"]
                else:
                    report["hole_termination_challenge"]["model_sha256"]=ending["training"]["model_sha256"]
            transfer=profiles.get("termination_transfer",{})
            if transfer.get("status")=="held":
                errors["hole termination transfer"]=transfer["reason"]
            depth=profiles.get("depth_challenge")
            if depth:
                report["hole_depth_challenge"]={k:v for k,v in depth.items() if k!="plan"}
                report["hole_depth_challenge"]["controls"]=len(depth.get("plan",{}).get("cases",[]))
                if depth["status"]=="held":
                    errors["hole depth challenge"]=depth["reason"]
            support=profiles.get("support_challenge")
            if support:
                report["hole_support_challenge"]={k:v for k,v in support.items() if k!="plan"}
                report["hole_support_challenge"]["controls"]=len(support.get("plan",{}).get("cases",[]))
                if support["status"]=="held":
                    errors["hole support challenge"]=support["reason"]
            for doc in documents.values():
                from WorkingRectangles import Bind as BindRectangles, BindRadial
                if doc["strict"] and doc.get("hole_owners"):
                    end=transfer.get("targets",{}).get(doc["sha256"])
                    if end:
                        source_end=doc.get("hole_ends",{}).get(end.get("owner"),{})
                        if end["status"]=="held":
                            doc["hole_termination"]=end
                        elif (end["status"]=="provisional" and end["source"]==doc["sha256"]
                                and doc["hole_owners"]==[end["owner"]] and end["publication"] is False
                                and source_end.get("status")=="provisional" and source_end["source"]==doc["sha256"]
                                and source_end["termination"]==end["termination"]
                                and dict(source_end["fields"]["provenance"],record_kind="moEndSpec_c.f0c") in end["provenance"]
                                and end["program_sha256"]==transfer["program"]["sha256"]
                                and Hash(Path(doc["source"]))==doc["sha256"]
                                and Hash(output/doc["directory"]/"document.json")==doc["document"]):
                            doc["hole_termination"]=end
                        else:
                            errors[doc["source"]]="hole termination owner binding changed"
                    from WorkingRectangles import BindHole
                    doc["hole_profile"]=BindHole(doc,output/doc["directory"],batch.get("hole_profiles",{}))
                    Save(output/doc["directory"]/"receipt.json",doc)
                if doc["strict"] and doc.get("revolve_owners"):
                    doc["revolve_rectangle"]=BindRadial(doc,output/doc["directory"],batch.get("revolve_rectangles",{}))
                    Save(output/doc["directory"]/"receipt.json",doc)
                rectangles=BindRectangles(doc,output/doc["directory"],batch.get("feature_rectangles",{}))
                if rectangles:
                    doc["feature_rectangles"]=rectangles
                    Save(output/doc["directory"]/"receipt.json",doc)
                timeline=batch.get("timelines",{}).get(doc["sha256"])
                if timeline and doc["strict"] and Hash(Path(doc["source"]))==doc["sha256"] and Hash(
                        output/doc["directory"]/"document.json")==doc["document"]:
                    doc["measured_timeline"]=timeline
                    match=batch.get("mirrors",{}).get(doc["sha256"])
                    if match:
                        if match.get("status")=="training_native_match" and match["fields"]!=(doc.get("mirror") or {}).get("fields"):
                            match=dict(status="held",reason="working and retained mirror fields differ")
                        doc["mirror_comparison"]=match
                    labels=batch.get("timeline_learning",{}).get("results",{}).get(doc["sha256"])
                    if labels:
                        doc["timeline_candidates"]=labels
                    sketch=batch.get("sketch_transfer",{}).get("targets",{}).get(doc["sha256"])
                    if sketch:
                        doc["sketch_candidates"]=sketch
                        rectangle=batch["sketch_transfer"].get("geometry",{}).get("targets",{}).get(doc["sha256"])
                        if rectangle:
                            doc["rectangle_geometry"]=rectangle
                    circle=batch.get("circle_transfer",{}).get("targets",{}).get(doc["sha256"])
                    if circle:
                        doc["circle_candidate"]=circle
                        geometry=batch["circle_transfer"].get("geometry",{}).get("targets",{}).get(doc["sha256"])
                        if geometry:
                            doc["circle_geometry"]=geometry
                    lengths=batch.get("sketch_lengths",{}).get(doc["sha256"])
                    if lengths:
                        doc["sketch_lengths"]=lengths
                    Save(output/doc["directory"]/"receipt.json",doc)
                cut=batch["experiments"].get("P04",{})
                if doc.get("cut_read") and cut.get("contract")=="conditional-cut":
                    from Independent.WorkingCut import BindCut
                    doc["cut_projection"]=BindCut(doc,cut)
                    validation=cut.get("validation",{})
                    admission=validation.get("admission",{})
                    if validation.get("status")=="held" or "validation_hold" in cut:
                        doc["cut_validation"]=dict(status="held",reason=cut.get("validation_hold",validation.get("reason")),
                            blockers=admission.get("blockers",[]),attempts=validation.get("attempts"),
                            disjoint_cases=sum(c["disjoint"] for c in admission.get("cases",[])),
                            capture_authorized=False)
                    qualified=validation.get("targets",{}).get(doc["sha256"])
                    if qualified:
                        if qualified.get("status")=="held":
                            doc["cut_validation"]=qualified
                        elif (qualified.get("source")==doc["sha256"] and qualified.get("document")==doc["document"]
                              and qualified.get("owner")==doc["cut_projection"].get("owner")
                              and Hash(Path(doc["source"]))==doc["sha256"]
                              and Hash(output/doc["directory"]/"document.json")==doc["document"]):
                            doc["cut_validation"]=qualified
                        else:
                            doc["cut_validation"]=dict(status="held",reason="working cut binding changed")
                    Save(output / doc["directory"] / "receipt.json",doc)
                measured=batch.get("measured_boss",{}).get("results",{}).get(doc["sha256"])
                if measured:
                    if Hash(Path(doc["source"])) != doc["sha256"]:
                        errors[doc["source"]]="source changed during boss comparison"
                    else:
                        doc["measured_boss"]=measured
                        Save(output / doc["directory"] / "receipt.json",doc)
                projected=batch.get("extrusions",{}).get("targets",{}).get(doc["sha256"])
                if projected:
                    if (Hash(Path(doc["source"]))!=doc["sha256"]
                            or Hash(output/doc["directory"]/"document.json")!=doc["document"]
                            or any(row["training_comparison"]["document"]!=doc["document"]
                                   for row in projected if "training_comparison" in row)):
                        errors[doc["source"]]="extrusion document changed during comparison"
                        continue
                    doc["extrusion_candidates"]=projected
                    Save(output / doc["directory"] / "receipt.json",doc)
            mass=batch["experiments"].get("mass_cache",{})
            if mass.get("status")=="retained_checks_passed":
                rules=run.parent.parent/"Rules"/"Mass"
                rules.mkdir(parents=True,exist_ok=True)
                proof=mass["proof"]
                from hashlib import sha256
                name=sha256(json.dumps(proof,sort_keys=True).encode()).hexdigest()
                path=rules/(name+".json")
                if not path.exists():
                    Save(path,proof)
                if json.loads(path.read_bytes())!=proof:
                    raise ValueError("mass publication changed")
                index_path=rules/(proof["scope"]+".json")
                if not index_path.exists():
                    with index_path.open("x",encoding="utf-8") as stream:
                        json.dump(dict(publication=name),stream)
                if json.loads(index_path.read_bytes())!={"publication":name}:
                    raise ValueError("conflicting mass publication")
                for doc in documents.values():
                    projection=mass["results"].get(doc["sha256"])
                    if projection and Hash(Path(doc["source"]))==doc["sha256"]:
                        doc["mass_cache"]=dict(projection,publication=name,learning=mass["learning"])
                        Save(output / doc["directory"] / "receipt.json",doc)
            sweep=batch["experiments"].get("revolve-midplane",{}).get("inference",{})
            if sweep.get("status")=="qualified_field" and batch["experiments"]["revolve-midplane"]["status"]=="qualified_field":
                for doc in documents.values():
                    retry=sweep["retries"].get(doc["sha256"])
                    candidate=sweep["working"].get(doc["sha256"])
                    if (retry or candidate) and doc["strict"]:
                        if Hash(Path(doc["source"]))!=doc["sha256"]:
                            errors[doc["source"]]="source changed during sweep learning"
                            continue
                        if retry:
                            doc["sweep"]=dict(rule=sweep["rule"],proof=sweep["publication"],**retry)
                        else:
                            doc["sweep_candidate"]=dict(rule=sweep["rule"],fields=candidate["fields"],
                                owner=candidate["row"]["owner"],reason=candidate["reason"])
                            errors[doc["source"]]=", ".join(filter(None,[errors.get(doc["source"]),candidate["reason"]]))
                        Save(output / doc["directory"] / "receipt.json",doc)
            radius=batch["experiments"].get("fillet-constant",{}).get("inference",{})
            if radius.get("status")=="qualified_field" and batch["experiments"]["fillet-constant"]["status"]=="qualified_field":
                for doc in documents.values():
                    from WorkingRadiusModel import Comparison
                    retry=radius["retries"].get(doc["sha256"]) or Comparison(radius,doc["sha256"])
                    candidates=radius.get("working",{}).get(doc["sha256"])
                    if (retry or candidates) and doc["strict"]:
                        if Hash(Path(doc["source"]))!=doc["sha256"]:
                            errors[doc["source"]]="source changed during radius learning"
                            continue
                        if retry:
                            doc["radius"]=dict(rule=radius["rule"],proof=radius["publication"],**retry)
                            from WorkingRadiusModel import Publish as PublishRadius
                            try:
                                doc["radius_model"]=PublishRadius(output/doc["directory"],doc,radius,reader)
                            except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc:
                                doc["radius_model"]=dict(status="held",reason=str(exc)[-400:])
                                errors[doc["source"]]=", ".join(filter(None,[errors.get(doc["source"]),"radius model held"]))
                        elif candidates:
                            doc["radius_candidates"]=candidates
                            if any(c["status"]!="native_field_match" for c in candidates):
                                errors[doc["source"]]=", ".join(filter(None,[errors.get(doc["source"]),"fillet ownership or build unverified"]))
                        Save(output / doc["directory"] / "receipt.json", doc)
            report["experiments"] = {name:dict(status=row["status"], reason=row["reason"], cases=len(row["cases"]))
                                     for name,row in batch["experiments"].items()}
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            errors["challenge planning"] = str(exc)
    Reconcile(documents,errors,output,Hash,Save)
    if libraries:
        from WorkingLibraries import ReconcileLibraries
        ReconcileLibraries(documents,errors,output,Hash,Save)
    from WorkingMateSources import Attach as LinkMateSources
    LinkMateSources(documents,errors,output,Hash,Save)
    if learning and any(item.get("mate_sources",{}).get("mates") for item in documents.values()):
        from WorkingMateSources import Plan as PlanMateControls
        try:
            controls=PlanMateControls(documents,run,runner_revision,Hash)
            if controls:
                report["mate_controls"]=controls
                errors["mate topology"]="native endpoint calibration and archive correspondence required"
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            errors["mate topology"]=str(exc)[:300]
    if learning and current_challenge and report.get("face_calibration",{}).get("status")=="prepared":
        try:
            from Independent.WorkingFaceOccurrence import Attach as Calibrate
            raw=(run/"Challenges.json").read_bytes()
            if hashlib.sha256(raw).hexdigest()!=current_challenge:
                raise ValueError("face calibration plan changed")
            challenge=json.loads(raw)["hole_profiles"]["face_calibration"]
            result=Calibrate(learning,challenge,run,Save,Hash)
            report["face_calibration_cycle"]=result
            if result["status"]=="held" and learning.get("face_occurrence_owner"):
                errors["face calibration cycle"]=result["reason"]
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError) as exc:
            errors["face calibration cycle"]=str(exc)[:280]
    if learning and current_challenge and report.get("hole_termination_challenge",{}).get("status")=="prepared":
        try:
            from Independent.WorkingHoleTermination import Attach as ValidateEnding,Targets as EndingTargets
            raw=(run/"Challenges.json").read_bytes()
            if hashlib.sha256(raw).hexdigest()!=current_challenge:
                raise ValueError("hole termination plan changed")
            profiles=json.loads(raw)["hole_profiles"]
            challenge=profiles["termination_challenge"]
            selected=EndingTargets(learning,documents,profiles,challenge["plan"]["snapshot"],challenge["sources"])
            report["hole_termination_holds"]=selected["held"]
            outcome=ValidateEnding(learning,challenge,run,Save,Hash,reader,selected["targets"])
            projection=outcome.get("termination_projection",{})
            if projection.get("status")=="complete":
                for doc in documents.values():
                    row=projection["targets"].get(doc["sha256"])
                    if not row:
                        continue
                    folder=output/doc["directory"]
                    if (not doc["strict"] or Hash(Path(doc["source"]))!=doc["sha256"]
                            or Hash(folder/"document.json")!=doc["document"]):
                        errors[doc["source"]]="hole termination source binding changed"
                        continue
                    if row["status"]=="held":
                        report["hole_termination_holds"][doc["sha256"]]=row
                    elif doc.get("hole_owners")!=[row["owner"]]:
                        errors[doc["source"]]="hole termination owner changed"
                        continue
                    doc["hole_termination_projection"]=row
                    Save(folder/"receipt.json",doc)
            report["hole_termination_cycle"]=outcome
            if outcome["status"]=="held":
                errors["hole termination qualification"]=outcome["reason"]
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError) as exc:
            errors["hole termination qualification"]=str(exc)[:280]
    if learning and current_challenge and report.get("hole_depth_challenge",{}).get("status")=="prepared":
        try:
            from Independent.WorkingHoleDepth import Attach as AttachDepth,Targets as DepthTargets
            raw=(run/"Challenges.json").read_bytes()
            if hashlib.sha256(raw).hexdigest()!=current_challenge:
                raise ValueError("hole depth plan changed")
            profiles=json.loads(raw)["hole_profiles"]
            challenge=profiles["depth_challenge"]
            selected=DepthTargets(learning,documents,profiles,challenge["plan"]["snapshot"],challenge["sources"])
            report["hole_depth_holds"]=selected["held"]
            depth_result=AttachDepth(learning,challenge,run,Save,Hash,reader,selected["targets"])
            projection=depth_result.get("depth_projection",{})
            if projection.get("status")=="complete":
                for doc in documents.values():
                    row=projection["targets"].get(doc["sha256"])
                    if not row:
                        continue
                    folder=output/doc["directory"]
                    if (not doc["strict"] or Hash(Path(doc["source"]))!=doc["sha256"]
                            or Hash(folder/"document.json")!=doc["document"]):
                        errors[doc["source"]]="hole depth source binding changed"
                        continue
                    if row["status"]=="held":
                        report["hole_depth_holds"][doc["sha256"]]=row
                    elif doc.get("hole_owners")!=[row["owner"]]:
                        errors[doc["source"]]="hole depth owner changed"
                        continue
                    doc["hole_depth_projection"]=row
                    Save(folder/"receipt.json",doc)
            report["hole_depth_qualification"]=depth_result
            if depth_result["status"]=="held":
                errors["hole depth qualification"]=depth_result["reason"]
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError) as exc:
            errors["hole depth qualification"]=str(exc)[:280]
    if learning and current_challenge and report.get("hole_support_challenge",{}).get("status")=="prepared":
        try:
            from Independent.WorkingHoleSupport import Attach as AttachSupport,Targets as SupportTargets
            raw=(run/"Challenges.json").read_bytes()
            if hashlib.sha256(raw).hexdigest()!=current_challenge:
                raise ValueError("hole support plan changed")
            profiles=json.loads(raw)["hole_profiles"]
            challenge=profiles["support_challenge"]
            selected=SupportTargets(learning,documents,profiles,challenge["plan"]["snapshot"],challenge["sources"])
            report["hole_support_holds"]=selected["held"]
            proof=AttachSupport(learning,challenge,run,Save,Hash,working_reader=reader,targets=selected["targets"])
            report["hole_support_cycle"]=proof
            if proof["status"]=="qualified_candidate" and proof.get("support_projection"):
                from Independent.WorkingQualifiedHoleSupport import Bind as BindSupport
                for doc in documents.values():
                    if doc.get("sha256") in selected["targets"]:
                        bound=BindSupport(doc,output/doc["directory"],run/"HoleSupportCycle.json",proof["sha256"])
                        doc["qualified_hole_support"]=bound
                        Save(output/doc["directory"]/"receipt.json",doc)
                        if bound["status"]=="held":
                            report["hole_support_holds"][doc["sha256"]]=bound
            if proof["status"]=="held":
                errors["hole support cycle"]=proof["reason"]
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError) as exc:
            errors["hole support cycle"]=str(exc)[:280]
    if learning and current_challenge and report.get("hole_termination_challenge",{}).get("status")=="prepared":
        try:
            from Independent.WorkingHoleDepth import Targets as ModelTargets
            from Independent.WorkingHoleModel import Attach as AttachModel
            raw=(run/"Challenges.json").read_bytes()
            if hashlib.sha256(raw).hexdigest()!=current_challenge:
                raise ValueError("hole model plan changed")
            profiles=json.loads(raw)["hole_profiles"]
            end_plan=profiles["termination_challenge"]
            selected=ModelTargets(learning,documents,profiles,end_plan["plan"]["snapshot"],end_plan["sources"])
            report["hole_model_holds"]=selected["held"]
            if selected["targets"]:
                models=AttachModel(learning,profiles.get("depth_challenge"),end_plan,
                    report.get("hole_depth_qualification"),report.get("hole_termination_cycle"),
                    run,Save,Hash,reader,selected["targets"],
                    support_challenge=profiles.get("support_challenge"),support_result=report.get("hole_support_cycle"))
                report["hole_models"]=models
                LinkModels(documents,models,output,run,errors)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError) as exc:
            errors["hole models"]=str(exc)[:280]
    if learning and learning.get("cut_owner") and current_challenge:
        try:
            raw=(run / "Challenges.json").read_bytes()
            if hashlib.sha256(raw).hexdigest()!=current_challenge:
                raise ValueError("challenge changed after planning")
            batch = json.loads(raw)
            if batch.get("experiments",{}).get("P04",{}).get("held_transitions"):
                report["held_case_bindings"] = BindHeld(run,learning,reader,current_challenge)
        except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as exc:
            errors["held case bindings"] = str(exc)
    if defer_publication:
        return report, lambda summary: PublishWorking(run, report, runner_revision, catalogue, summary)
    return PublishWorking(run, report, runner_revision, catalogue)


def PublishWorking(run, report, runner_revision, catalogue, summary=None):
    reader, documents, errors = report["reader"], report["documents"], report["holds"]
    index = run / "Output" / "Documents.json"
    if catalogue is not None:
        from Independent.ScalarExposure import CheckHistory
        if Hash(Path(reader["scalar_catalogue"])) != reader["scalar_catalogue_sha256"]:
            raise ValueError("scalar catalogue changed during working read")
        CheckHistory(reader["scalar_catalogue"], catalogue)
    if any(entry.get("relationships") for entry in documents.values()):
        from Independent.WorkingRelationships import discovery
        review = discovery(documents, index.parent, reader["revision"], Hash)
        CheckedReader(reader)
        report["relationship_discovery"] = review
        if summary is not None and (review["ranked"] or review["unavailable"]):
            rows = ["", "Unresolved research relationships by distinct file hash (no capture authorized)"]
            for gap in review["ranked"]:
                rows.append(f"{gap['files']} | {gap['stage']} | {gap['reason']}")
            for pin, reason in review["unavailable"].items():
                rows.append(f"{pin} | unavailable | {reason}")
            summary += "\n" + "\n".join(rows)
    if any(path.lower().endswith(".sldprt") for path in (*documents, *errors)):
        from Independent.GapRanking import Rank
        # Class identity decodes with the same pinned reader that produced these documents.
        library = str(Path(reader["root"]) / "src")
        if library not in sys.path:
            sys.path.insert(0, library)
        sys.path.append(str(Path(__file__).resolve().parent / "Independent"))
        CheckedReader(reader)
        try:
            ranking = Rank(documents, errors, index.parent, reader["revision"], Hash)
        except (ValueError, KeyError, TypeError, OSError, AttributeError, ImportError) as exc:
            errors["gap ranking"] = str(exc)[:280] or type(exc).__name__
            (run / "GapRanking.json").unlink(missing_ok=True)
            if summary is not None:
                summary += "\n\nGap ranking held " + errors["gap ranking"]
        else:
            Save(run / "GapRanking.json", ranking)
            report["gap_ranking"] = dict(artifact="GapRanking.json", sha256=Hash(run / "GapRanking.json"),
                parts=len(ranking["parts"]), designs=ranking["designs"], unavailable=len(ranking["unavailable"]),
                gaps=len(ranking["ranked"]), capture_authorized=False)
            if summary is not None:
                rows = ["", "Highest ranked gaps by distinct design (no capture authorized)"]
                for gap in [g for g in ranking["ranked"] if g["category"] != "housekeeping"][:15]:
                    owner = gap["owner"] or {}
                    rows.append(f"{gap['designs']} | {gap['category']} | {gap['stage']} | "
                                f"{owner.get('native_class') or owner.get('native_type') or '-'} | {gap['reason']}")
                summary += "\n" + "\n".join(rows)
    if runner_revision:
        from WorkingResume import Runner
        Runner(Path(__file__).resolve().parents[4], runner_revision)
        report["verified_runner_revision"] = runner_revision
    Save(run / "Retry.json", [{"source": key, "reason": reason, "findings": documents.get(key, {}).get("findings", [])}
                              for key, reason in errors.items()])
    if summary is not None:
        temporary = run / "Results.tmp"
        temporary.write_text(summary, encoding="utf-8")
        temporary.replace(run / "Results.txt")
    report["state"] = "held" if errors else "research"
    Save(index, report)
    return report


if __name__ == "__main__":
    ReadOne(*map(Path,sys.argv[1:4]),bool(int(sys.argv[4])),sys.argv[5],len(sys.argv)<7 or sys.argv[6]=="1")
