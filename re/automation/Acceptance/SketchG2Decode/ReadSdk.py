import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve(strict=True);manifest=Path(sys.argv[2]).resolve(strict=True);output=Path(sys.argv[3]).resolve();output.mkdir(exist_ok=False)
sys.path[:0]=[str(root/'src'),str(root/'re/automation')]
from FailureRecovery.PublicDocument import PublicDocument
from FailureRecovery.CompareDocument import CompareDocument
from ReaderEvidence import reader_evidence
from FailureRecovery.Fingerprints import SourceFingerprint
from convert.adapters.solidworks.Core.Adapter import SemanticShaTwo
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from interchange import CadDocument
pins=SourceFingerprint(root,'public_decode_document');rows=[]
for index,entry in enumerate(json.loads(manifest.read_bytes())['inputs']):
    raw=Path(entry['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==entry['source_sha256']
    report,neutral=PublicDocument(raw,'solidworks');assert report['status']=='parsed' and report['deterministic']
    document=json.loads(neutral);evidence=reader_evidence(document,native_evidence=entry['native_evidence']);compared=CompareDocument(raw,report,neutral,entry['native_evidence'])
    assert compared['portable_complete'] is False and compared['status']=='unresolved'
    semantic=SemanticShaTwo(CadDocument.from_json(neutral));assert document['metadata']['solidworks_source_semantic_sha256']==semantic
    path=output/(str(index)+'.json');path.write_text(neutral,encoding='utf-8',newline='\n')
    typed={'status':'excluded_scale_suffix_owner'}
    if entry['recipe']!='scale-body':
        entries=None
        try:
            linked=ReadNativeLink(SldprtArchive.from_bytes(raw),0,ReadSource=True);entries=linked.ResolvedValue.MapValue.EntriesValue;typed={'status':'parsed'}
        except (ValueError,TypeError,KeyError) as error:
            typed={'status':'refused','error_type':type(error).__name__,'reason':str(error)};tb=error.__traceback__
            while tb:
                if tb.tb_frame.f_code.co_name=='ReadResolvedMut' and 'ReaderValue' in tb.tb_frame.f_locals:entries=tuple(tb.tb_frame.f_locals['ReaderValue'].MapValue.EntryMap.values())
                tb=tb.tb_next
        nodes=[e.EntryValue for e in entries or () if isinstance(e.EntryValue,ArchiveNode) and e.EntryValue.EndOffset is not None]
        typed['point_distances']=sum(n.ClassValue.NameValue=='sgPntPntDist' for n in nodes)
        typed['reference_handles']=sum(n.ClassValue.NameValue=='moSkDimHandleValG2_c' for n in nodes)
        archive=SldprtArchive.from_bytes(raw)
        try:ReadNativeLink(archive,0,ReadSource=False);typed['cold_status']='parsed'
        except (ValueError,TypeError,KeyError) as error:typed['cold_status']='refused';typed['cold_reason']=str(error)
    rows.append({'key':entry['key'],'source_sha256':entry['source_sha256'],'neutral_sha256':report['neutral_sha256'],'neutral_file':str(path),'semantic_sha256':semantic,'unresolved':evidence['unresolved'],'report':compared,'typed':typed})
    if (index+1)%16==0:print('sdk processed '+str(index+1),flush=True)
assert SourceFingerprint(root,'public_decode_document')==pins
(output/'SdkSources.json').write_text(json.dumps(pins,indent=2)+'\n',encoding='utf-8',newline='\n')
(output/'Results.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'archives':len(rows),'unresolved':sum(len(r['unresolved']) for r in rows),'portable_complete':False}))
