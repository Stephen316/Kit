# SPDX-License-Identifier: MIT
"""Bind flat mate occurrence identifiers to their source XML owners."""
from hashlib import sha256
from pathlib import Path
import xml.etree.ElementTree as ET

from AssemblyMateCorrelation import Reader, CompareVerified
from AssemblyMatePlacements import Direct
from InferenceGrid.Authoring.ProgressCapture import Worktree
from WorkingMateSources import Check, Read, Unique


def Observe(entry,documents,output,hash_file,reader):
    Check(entry["revision"]==reader["revision"],"working reader revision differs")
    placements=Direct(entry,documents,output,hash_file)
    source=Path(entry["source"]).absolute()
    raw=source.read_bytes()
    Check(sha256(raw).hexdigest()==entry["sha256"],"working assembly source changed")
    sdk=Reader(reader)
    from convert.adapters.solidworks import SldprtArchive
    stream=SldprtArchive.from_bytes(raw).require("swXmlContents/COMPINSTANCETREE")
    Check(len(stream)<=64*1024*1024,"component tree exceeds bounded size")
    root=ET.fromstring(stream)
    elements=[item for item in root.iter() if item.tag=="{http://www.solidworks.com/sw2003/schema}swReference"]
    references=Unique(elements,lambda item:item.get("id"))
    doc=Read(Path(output)/entry["directory"]/"document.json",entry["document"])
    instances=Unique(doc["assembly"]["instances"]["$tuple"],lambda item:item["id"])
    root_id=doc["assembly"]["root_definition_id"]
    root_instances=[item for item in instances.values() if item["owner_definition_id"]==root_id]
    ids=[item["attributes"].get("native_feature_id") for item in root_instances]
    rows=[]
    for row in placements["rows"]:
        if row["status"]!="source_consistent":
            rows.append(row);continue
        try:
            instance=instances[row["instance"]]
            token=row["instance"].removeprefix("sldasm:instance:")
            Check(token.isascii() and token.isdecimal() and str(int(token))==token,"noncanonical occurrence identity")
            element=references[token]
            swid=instance["attributes"].get("native_feature_id")
            Check(type(swid) is int and swid>=0 and ids.count(swid)==1 and element.get("swID")==str(swid),"component id ambiguous or differs")
            definition=instance["definition_id"].removeprefix("sldasm:definition:")
            Check(element.get("swModelRef")==definition and element.get("swConfigurationName")==row["configuration"],"XML occurrence owner differs")
            rows.append(dict(**row,archive_occurrence_id=int(token),source_component_id=swid,
                component_id_semantics="not_established"))
        except (ValueError,TypeError,KeyError,IndexError) as exc:
            rows.append(dict(mate=row["mate"],entity=row["entity"],status="held",reason=str(exc)[:240]))
    Check(source.read_bytes()==raw,"working assembly changed during inspection")
    Worktree(sdk,reader["revision"])
    return dict(source=entry["sha256"],document=entry["document"],placement=entry["assembly_placement"]["sha256"],
        component_tree_sha256=sha256(stream).hexdigest(),reader=reader,rows=rows,
        component_id_semantics="not_established",native_acceptance="not_established")


def Compare(entry,documents,working_output,hash_file,reader,capture_output,receipt_pin,source_root,source_revision):
    working=Observe(entry,documents,working_output,hash_file,reader)
    native=CompareVerified(capture_output,receipt_pin,reader,source_root,source_revision)
    matches=[row for row in native["rows"] if row["source"]==working["source"] and row["status"]=="observed"]
    results=[]
    for row in working["rows"]:
        if row["status"]!="source_consistent":
            results.append(row);continue
        selected=[]
        for proof in matches:
            if proof["mate_id"]!=row["mate"]: continue
            paths=[path for path in proof["paths"] if path["entity"]==row["entity"] and path["instance"]==row["instance"] and path["source"]==row["component_sha256"]]
            owners=[item for item in proof["native_component_ids"] if item["source"]==row["component_sha256"] and item["configuration"]==row["configuration"]]
            if len(paths)==len(owners)==1 and type(owners[0]["component_id"]) is int:
                selected.append(owners[0]["component_id"])
        if not selected or len(set(selected))!=1:
            results.append(dict(mate=row["mate"],entity=row["entity"],status="held",reason="native component identity absent or ambiguous"));continue
        value=selected[0]
        results.append(dict(mate=row["mate"],entity=row["entity"],status="observed_equal" if value==row["source_component_id"] else "observed_different",
            source_component_id=row["source_component_id"],native_component_id=value,component_sha256=row["component_sha256"]))
    return dict(source=working["source"],component_tree_sha256=working["component_tree_sha256"],receipt_sha256=receipt_pin,
        rows=results,transfer="not_established",native_acceptance="not_established")
