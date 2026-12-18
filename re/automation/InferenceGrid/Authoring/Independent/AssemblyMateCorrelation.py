# SPDX-License-Identifier: MIT
"""Correlate directly declared mate classes to source-bound native observations."""
from hashlib import sha256
from pathlib import Path
import sys

from InferenceGrid.Authoring.ProgressCapture import Worktree, Read
from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid


def Check(ok,reason):
    if not ok:
        raise ValueError(reason)


def Reader(reader):
    root=Path(reader["root"]).absolute()
    Check(root.resolve(strict=True)==root,"redirected mate reader")
    Worktree(root,reader["revision"])
    Check(sha256((root/"re/automation/Corpus.json").read_bytes()).hexdigest()==reader["manifest_sha256"],"mate reader manifest changed")
    sys.path.insert(0,str(root/"src"))
    import convert
    Check(Path(convert.__file__).resolve().is_relative_to(root/"src"),"different mate reader already loaded")
    return root


def Inventory(source,pin,reader):
    source=Path(source).absolute()
    Check(source.resolve(strict=True)==source and source.suffix.lower()==".sldasm","invalid mate source")
    raw=source.read_bytes()
    Check(sha256(raw).hexdigest()==pin,"mate source changed")
    root=Reader(reader)
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Assembly.Assembly import DecodeNativeAsm, ParseMatePlan, BuildMateRecs
    from InferenceGrid.Authoring.Independent.AssemblyMateClassMap import Candidate
    archive=SldprtArchive.from_bytes(raw)
    native=DecodeNativeAsm(archive,IncludeTessellation=False)
    rows=[]
    for group in native.mate_lists:
        stream=archive.require(group.stream)
        plan=ParseMatePlan(stream,group.stream)
        records=BuildMateRecs(stream,plan)
        try:
            candidates=Candidate(stream,plan,records)
        except (ValueError,TypeError,IndexError,UnicodeError):
            candidates={}
        Check(len(records)==len(group.mates),"mate record count differs")
        for record,mate in zip(records,group.mates,strict=True):
            Check((record.start,record.end-record.start,record.name)==(mate.record_offset,mate.record_length,mate.name),"mate span differs")
            rows.append(dict(name=record.name,owner=group.owner_definition_id,stream=group.stream,
                offset=record.start,length=record.end-record.start,stream_sha256=sha256(stream).hexdigest(),
                native_class=record.class_name or None,class_token=record.class_token,
                class_status="direct_declaration" if record.class_name else "unresolved_reference",
                class_reference_candidate=candidates.get(record.start)))
    Check(source.read_bytes()==raw,"mate source changed during inspection")
    Worktree(root,reader["revision"])
    return dict(source=pin,reader=reader,records=rows,native_acceptance="not_established")


def CompareVerified(output,receipt_pin,reader,source_root,source_revision):
    output=Path(output).absolute(); root=Path(source_root).absolute()
    Check(root.resolve(strict=True)==root and Path(__file__).resolve().is_relative_to(root),"wrong capture checkout")
    Check(output.resolve(strict=True)==output and not output.is_relative_to(root),"invalid capture output")
    Worktree(root,source_revision)
    case=Read(output/"ConfiguredCase.json")
    Check(case.get("recipe") in ("assembly-parallel-face-qualification","assembly-coincident-face-qualification",
        "assembly-perpendicular-face-qualification","assembly-concentric-face-qualification"),"unsupported mate fixture")
    receipt=output/case["recipe"]/"receipt.json"
    Read(receipt,receipt_pin)
    sdk=Reader(reader)
    accepted=VerifySolid(case,output)
    Check(accepted["verification_mode"]=="fresh_process" and accepted["case"]==case,"unverified native receipt")
    from InferenceGrid.Authoring.AssemblyInputs import LinkedDocument
    observations=accepted["measurements"]["observations"]
    measured=observations["assembly_mate_identity"]["reopened_files"]
    files={entry["sha256"]:output.parent/entry["file"] for entry in case["prerequisites"]}
    Check(len(files)==2,"component source pins are ambiguous")
    result=[]
    for archive in accepted["archives"]:
        source=Path(archive["path"]).absolute();pin=archive["sha256"];name=archive["file"]
        inventory=Inventory(source,pin,reader)
        native=measured[name]["mates"]
        Check(len(native)==1 and native[0]["status"]=="observed","native mate roster ambiguous")
        match=[row for row in inventory["records"] if row["name"]==native[0]["feature_name"]]
        if len(match)!=1 or match[0]["class_status"]!="direct_declaration":
            result.append(dict(source=pin,file=name,status="held",reason="mate class or feature identity ambiguous"));continue
        row=match[0]
        doc=LinkedDocument(source.read_bytes(),files,observations["reopened_files"][name]["components"])
        links=[mate for mate in doc.assembly.mates if mate.name==row["name"] and len(mate.provenance.spans)==1 and
               (mate.provenance.spans[0].stream,mate.provenance.spans[0].offset,mate.provenance.spans[0].length)==(row["stream"],row["offset"],row["length"])]
        Check(len(links)==1,"mate feature span not unique")
        instances={item.id:item for item in doc.assembly.instances};definitions={item.id:item for item in doc.assembly.definitions};entities={item.id:item for item in doc.assembly.mate_entities}
        Check(len(instances)==len(doc.assembly.instances) and len(definitions)==len(doc.assembly.definitions) and len(entities)==len(doc.assembly.mate_entities),"duplicate mate graph identity")
        owners=[];paths=[]
        for entity_id in links[0].entity_ids:
            entity=entities[entity_id]
            Check(len(entity.instance_path)==1,"nested or empty endpoint path")
            instance=instances[entity.instance_path[0]]
            Check(instance.owner_definition_id==links[0].owner_definition_id and not instance.suppressed,"unresolved endpoint occurrence")
            definition=definitions[instance.definition_id]
            owners.append(definition.source_sha256)
            paths.append(dict(entity=entity.id,instance=instance.id,source=definition.source_sha256))
        expected=[end["component_source_sha256"] for end in native[0]["endpoints"]]
        Check(len(owners)==len(expected)==2 and len(set(owners))==2 and set(owners)==set(expected)==set(files),"native and decoded endpoint owners differ")
        result.append(dict(source=pin,file=name,status="observed",native_type=native[0]["mate_type"],
            native_feature=native[0]["feature_name"],native_endpoints=sorted(expected),mate_id=links[0].id,paths=paths,record=row,
            native_component_ids=[dict(source=end["component_source_sha256"],component_id=end["component_id"],
                                       configuration=end["configuration"]) for end in native[0]["endpoints"]],
            topology="unresolved",archive_face_correspondence="not_established"))
    Read(receipt,receipt_pin);Worktree(root,source_revision);Worktree(sdk,reader["revision"])
    return dict(status="observed_correlations" if all(row["status"]=="observed" for row in result) else "held",
        source_revision=source_revision,receipt_sha256=receipt_pin,reader=reader,
        native_build=accepted["measurements"].get("exact_application_build"),
        executable_version=accepted["measurements"].get("executable_file_version"),
        configuration_sha256=accepted["configuration_sha256"],rows=result,
        transfer="not_established",native_acceptance="not_established")


def BindWorking(output,receipt_pin,reader,source_root,source_revision,working_source,mate_sources,mate_sources_pin):
    evidence=CompareVerified(output,receipt_pin,reader,source_root,source_revision)
    source=Path(working_source).absolute()
    Check(source.resolve(strict=True)==source,"redirected working assembly")
    raw=source.read_bytes();pin=sha256(raw).hexdigest()
    links=Read(Path(mate_sources).absolute(),mate_sources_pin)
    Check(links["source"]==pin,"working mate links differ from source")
    result=[]
    for row in evidence["rows"]:
        if row["source"]!=pin or row["status"]!="observed": continue
        record=row["record"]
        candidates=[m for m in links["mates"] if (m["span"]["stream"],m["span"]["offset"],m["span"]["length"])==(record["stream"],record["offset"],record["length"])]
        Check(len(candidates)==1,"working mate span ambiguous")
        mate=candidates[0]
        Check(mate["mate"]==row["mate_id"],"working mate identity differs")
        paths=[dict(entity=e["entity"],instance=e["chain"][0]["instance"],source=e["chain"][0]["component"]["source"]) for e in mate["entities"] if len(e["chain"])==1]
        Check(len(paths)==2 and sorted(paths,key=lambda p:p["entity"])==sorted(row["paths"],key=lambda p:p["entity"]),"working endpoint owners differ")
        result.append(dict(mate=mate["mate"],native_type=row["native_type"],native_class=record["native_class"],
                           source=pin,receipt_sha256=receipt_pin,topology="unresolved"))
    Check(source.read_bytes()==raw,"working assembly changed during comparison")
    return dict(status="source_bound" if result else "held",source=pin,mates=result,
        mate_sources_sha256=mate_sources_pin,transfer="not_established",native_acceptance="not_established")
