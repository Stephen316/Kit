# SPDX-License-Identifier: MIT
"""Attach a pinned source-only assembly audit to a working-file receipt."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile


def Annotate(entry, folder, reader):
    if Path(entry['source']).suffix.casefold() != '.sldasm':
        return
    try:
        folder = Path(folder)
        target = folder / 'document.json'
        if entry.get('strict') is not True or entry.get('revision') != reader['revision']:
            raise ValueError('strict working reader receipt required')
        proc = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).resolve())],
                              input=json.dumps([entry, str(target), reader]).encode(),
                              capture_output=True, timeout=180)
        if proc.returncode:
            raise ValueError(proc.stderr.decode(errors='replace')[-350:])
        result = json.loads(proc.stdout)
        if not result['comparison']['all_match']:
            raise ValueError('serialized occurrence transforms differ from saved source')
        artifact = folder / 'AssemblyPlacement.json'
        with tempfile.NamedTemporaryFile(dir=folder, prefix='.assembly-placement-', delete=False) as temp:
            temporary = Path(temp.name)
            temp.write(proc.stdout)
        try:
            temporary.replace(artifact)
        finally:
            temporary.unlink(missing_ok=True)
        audit = result['audit']
        if 'mate_classes' in result:
            classes=result['mate_classes']
            records=classes.get('records',[])
            entry['mate_classes']=dict(status=classes['status'],reason=classes.get('reason'),
                declared=sum(row['class_status']=='direct_declaration' for row in records),
                unresolved=sum(row['class_status']=='unresolved_reference' for row in records),
                artifact=artifact.name,sha256=sha256(proc.stdout).hexdigest(),native_acceptance='not_established')
        entities = [e for mate in audit['mates'] for e in mate['entities']]
        entry['assembly_placement'] = dict(status='source_consistent', artifact=artifact.name,
            sha256=sha256(proc.stdout).hexdigest(), occurrences=len(audit['occurrences']),
            mates=len(audit['mates']), entities=len(entities),
            entities_with_selectors=sum(bool(e['persistent_references']) for e in entities),
            topology='unresolved', native_acceptance='not_established')
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        entry['assembly_placement'] = dict(status='held', reason=str(exc)[-350:],
                                           topology='unresolved', native_acceptance='not_established')


def _run(entry, document_path, reader):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here / 'Independent'), str(here), str(here.parents[1])]
    from AssemblyPlacementAudit import Inspect, CompareDocument
    document = Path(document_path).read_bytes()
    if sha256(document).hexdigest() != entry['document']:
        raise ValueError('working document pin changed')
    parsed = json.loads(document)
    if (entry.get('strict') is not True or entry.get('revision') != reader['revision']
            or parsed['source']['sha256'] != entry['sha256']
            or parsed['source']['path'] != entry['source']
            or parsed['source']['format_id'] != 'solidworks.sldasm'):
        raise ValueError('working receipt and document binding changed')
    audit = Inspect(entry['source'], entry['sha256'], reader)
    comparison = CompareDocument(audit, document_path, entry['document'])
    result=dict(audit=audit, comparison=comparison)
    if audit["mates"]:
        try:
            from AssemblyMateCorrelation import Inventory
            classes=Inventory(entry["source"],entry["sha256"],reader)
            spans={(m["owner_definition_id"],m["stream"],m["record_offset"],m["record_length"],m["name"])
                   for m in audit["mates"]}
            recorded={(m["owner"],m["stream"],m["offset"],m["length"],m["name"]) for m in classes["records"]}
            if spans!=recorded or len(spans)!=len(audit["mates"]) or len(recorded)!=len(classes["records"]):
                raise ValueError("mate class spans do not match the placement audit")
            result["mate_classes"]=dict(classes,status="source_only")
        except (ValueError,TypeError,KeyError,OSError,ImportError,RuntimeError,AttributeError,subprocess.SubprocessError) as exc:
            result["mate_classes"]=dict(status="held",reason=str(exc)[:240])
    return result


def PlanStates(documents,run,revision,save,hash_file,host=None):
    owners={}
    for doc in documents.values():
        placement=doc.get("assembly_placement",{})
        if placement.get("status")!="source_consistent" or not placement.get("occurrences"):
            continue
        folder=run/"Output"/doc["directory"]
        if (doc.get("strict") is not True or hash_file(Path(doc["source"]))!=doc["sha256"]
                or hash_file(folder/"document.json")!=doc["document"]
                or hash_file(folder/"AssemblyPlacement.json")!=placement["sha256"]):
            raise ValueError("assembly placement evidence changed")
        owners[doc["sha256"]]=placement["sha256"]
    if not owners:
        raise ValueError("no strict assembly occurrences")
    request=run/"AssemblyStateCases.json"
    save(request,dict(schema_version=2,document_demonstrators=["assembly-component-state"]))
    pin=hash_file(request)
    child=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"states",str(request),revision],
                         input=json.dumps(host).encode(),capture_output=True,timeout=600)
    if child.returncode:
        raise ValueError(child.stderr.decode(errors="replace")[-260:])
    plan,controller=json.loads(child.stdout)
    if hash_file(request)!=pin or plan["source_revision"]!=revision or plan["document_demonstrators"] is not True:
        raise ValueError("assembly control request changed")
    target=run/"AssemblyStatePlan.json"
    save(target,plan)
    return dict(status="prepared",controller=controller,sources=owners,request=request.name,request_sha256=pin,
                artifact=target.name,sha256=hash_file(target),samples=len(plan["samples"]),
                capture_authorized=False,registry_admission=False)


def StatePlan(request,revision):
    root=Path(__file__).resolve().parents[4]
    sys.path[:0]=[str(root/"re/automation"),str(root/"src")]
    from InferenceGrid.FeatureCatalogue import ReadCatalogue
    from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
    from InferenceGrid.Authoring.ProgressCapture import Worktree
    Worktree(root,revision)
    catalogue=ReadCatalogue(root/"re/solidworks/PlannerCatalog/Sources/FeaturePlan.json",None)
    plan=BuildAuthorPlan({"solidworks":catalogue},revision,Path(request))
    Worktree(root,revision)
    host=json.load(sys.stdin)
    controller=None
    if host:
        try:
            from InferenceGrid.Authoring.AssemblyController import Stage
            controller=Stage(root,plan,Path(request),catalogue,host)
        except (ValueError,TypeError,KeyError,ImportError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            controller=dict(status="held",reason=str(exc)[:280],capture_authorized=False)
    Worktree(root,revision)
    return plan,controller


if __name__ == '__main__':
    result=StatePlan(*sys.argv[2:]) if sys.argv[1:2]==['states'] else _run(*json.load(sys.stdin))
    print(json.dumps(result, allow_nan=False, ensure_ascii=True))
