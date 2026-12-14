import json,sys
from pathlib import Path
from hashlib import sha256
root=Path(sys.argv[1]).resolve(strict=True);manifest=Path(sys.argv[2]).resolve(strict=True);output=Path(sys.argv[3]).resolve();output.mkdir(exist_ok=False)
sys.path[:0]=[str(root/'src'),str(root/'re/automation')]
from FailureRecovery.PublicDocument import PublicDocument
from FailureRecovery.CompareDocument import CompareDocument
from ReaderEvidence import reader_evidence
from FailureRecovery.Fingerprints import SourceFingerprint
pins=SourceFingerprint(root,'public_decode_document')
rows=[]
for index,entry in enumerate(json.loads(manifest.read_bytes())['inputs']):
    raw=Path(entry['path']).read_bytes();assert sha256(raw).hexdigest()==entry['source_sha256'];report,neutral=PublicDocument(raw,'solidworks');assert report['status']=='parsed' and report['deterministic'];document=json.loads(neutral);checked=reader_evidence(document,native_evidence=entry['native_evidence']);compared=CompareDocument(raw,report,neutral,entry['native_evidence']);assert compared['portable_complete'] is False and compared['status']=='unresolved';target=output/(str(index)+'.json');target.write_text(neutral,encoding='utf-8');rows.append({'key':entry['key'],'source_sha256':entry['source_sha256'],'neutral_sha256':report['neutral_sha256'],'neutral_file':str(target),'unresolved':checked['unresolved'],'report':compared})
assert SourceFingerprint(root,'public_decode_document')==pins
(output/'SdkSources.json').write_text(json.dumps(pins,indent=2)+'\n')
(output/'Results.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps({'archives':len(rows),'unresolved':sum(len(row['unresolved']) for row in rows),'portable_complete':False}))
