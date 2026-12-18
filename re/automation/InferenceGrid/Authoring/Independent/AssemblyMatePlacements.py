# SPDX-License-Identifier: MIT
"""Recover independently bound direct component placements from partial mates."""
from math import isfinite
from pathlib import Path

from WorkingMateSources import Check, Read, Unique


def Direct(entry, documents, output, hash_file):
    output=Path(output).absolute()
    Check(output.resolve(strict=True)==output,"redirected working output")
    folder=output/entry["directory"]
    placement=entry["assembly_placement"]
    source=Path(entry["source"]).absolute()
    Check(entry["strict"] is True and placement["status"]=="source_consistent" and
          source.resolve(strict=True)==source and hash_file(source)==entry["sha256"],"unbound assembly source")
    audit=Read(folder/"AssemblyPlacement.json",placement["sha256"])["audit"]
    doc=Read(folder/"document.json",entry["document"])
    Check(audit["source_sha256"]==doc["source"]["sha256"]==entry["sha256"] and
          audit["reader"]["revision"]==entry["revision"],"assembly source or reader differs")
    assembly=doc["assembly"]
    definitions=Unique(assembly["definitions"]["$tuple"],lambda x:x["id"])
    instances=Unique(assembly["instances"]["$tuple"],lambda x:x["id"])
    entities=Unique(assembly["mate_entities"]["$tuple"],lambda x:x["id"])
    occurrences=Unique(audit["occurrences"],lambda x:x["id"])
    components=Unique(entry["components"],lambda x:x["definition"])
    records=Unique(audit["mates"],lambda x:(x["owner_definition_id"],x["stream"],x["record_offset"],x["record_length"]))
    rows=[];verified_sources={}
    for mate in assembly["mates"]["$tuple"]:
        try:
            span,=mate["provenance"]["spans"]["$tuple"]
            key=(mate["attributes"]["native_owner_definition_id"],span["stream"],span["offset"],span["length"])
            record=records[key]
            Check(mate["owner_definition_id"]=="sldasm:definition:"+str(key[0]) and
                  mate["attributes"]["native_kind"]==record["kind"] and
                  len(mate["entity_ids"]["$tuple"])==len(record["entities"]),"mate record differs")
        except (ValueError,TypeError,KeyError,IndexError) as exc:
            rows.append(dict(mate=mate.get("id"),status="held",reason=str(exc)[:240]))
            continue
        for entity_id,native in zip(mate["entity_ids"]["$tuple"],record["entities"],strict=True):
            try:
                entity=entities[entity_id]
                route=native["occurrence_ids"]
                Check(len(route)==1 and native["path_resolution"]=="unique_name_path","nested or unresolved occurrence")
                instance_id="sldasm:instance:"+str(route[0])
                Check(entity["owner_definition_id"]==mate["owner_definition_id"] and
                      entity["instance_path"]["$tuple"]==[instance_id] and
                      entity["attributes"]["component_path"]==native["component_path"],"endpoint route differs")
                instance=instances[instance_id]; occurrence=occurrences[route[0]]
                definition=definitions[instance["definition_id"]]; edge=components[instance["definition_id"]]
                Check(instance["owner_definition_id"]==mate["owner_definition_id"]==assembly["root_definition_id"] and
                      mate["owner_definition_id"]=="sldasm:definition:"+str(occurrence["owner_definition_id"]) and
                      instance["definition_id"]=="sldasm:definition:"+str(occurrence["definition_id"]) and
                      instance["suppressed"] is False,"occurrence ownership differs")
                child=documents[edge["source"]]
                Check(edge["status"] in ("linked","linked_with_holds") and child["strict"] is True and
                      edge["directory"]==child["directory"] and edge["document"]==child["document"] and
                      edge["document_id"]==definition["document_id"] and edge["source"]==definition["source_path"] and
                      edge["sha256"]==definition["source_sha256"]==child["sha256"]==hash_file(Path(edge["source"])),"component source differs")
                path=Path(edge["source"]).absolute()
                Check(path.resolve(strict=True)==path,"redirected component source")
                target=Read(output/child["directory"]/"document.json",child["document"])
                config=definition["configuration_name"]
                selected=[c for c in target["configurations"]["$tuple"] if c["name"]==config]
                Check(target["source"]["sha256"]==child["sha256"] and config and len(selected)==1 and
                      instance["configuration_name"]==edge["configuration"]==config,"component configuration differs")
                matrix=occurrence["matrix_mm"]
                Check(len(matrix)==4 and all(isinstance(row,list) and len(row)==4 for row in matrix) and
                      all(type(v) in (int,float) and isfinite(v) for row in matrix for v in row),"invalid occurrence matrix")
                Check([v for row in matrix for v in row]==instance["transform"]["values"]["$tuple"] and
                      occurrence["native_transform"]==instance["attributes"]["native_transform"]["$tuple"],"occurrence transform differs")
                Check(path not in verified_sources or verified_sources[path]==child["sha256"],"conflicting component pins")
                verified_sources[path]=child["sha256"]
                rows.append(dict(mate=mate["id"],entity=entity_id,status="source_consistent",instance=instance_id,
                    definition=instance["definition_id"],component_sha256=child["sha256"],configuration=config,
                    matrix_mm=matrix,matrix_scope="root_occurrence_xml_mirror",topology="unresolved"))
            except (ValueError,TypeError,KeyError,IndexError,OSError) as exc:
                rows.append(dict(mate=mate["id"],entity=entity_id,status="held",reason=str(exc)[:240]))
    Check(hash_file(source)==entry["sha256"],"assembly source changed during placement inspection")
    Check(all(hash_file(path)==pin for path,pin in verified_sources.items()),"component source changed during placement inspection")
    return dict(source=entry["sha256"],document=entry["document"],placement=placement["sha256"],rows=rows,
                semantic_scope="source_consistency_only",nested_composition="unverified",native_acceptance="not_established")
