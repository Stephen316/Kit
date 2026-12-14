import json
from hashlib import sha256
from pathlib import Path
from Artifacts import Artifacts
from InferenceGrid.Authoring.ReadNative import ReadBundle
from InferenceGrid.Authoring.ReadNativeEvidence import BindNativeEvidence


def BuildInputs(corpora, output):
    directory=output/'Archives';directory.mkdir();rows=[];controls=[]
    for corpus in corpora:
        families=set();selected=0
        for sample in corpus['samples']:
            control=corpus['run']=='ContinuousCatalogue20261205'
            archives=sample['archives']
            if control:
                archives=[a for a in archives if any(x['reason']=='uninterpreted_native_code' for x in a.get('unresolved',[]))][:1]
                if not archives or selected>=2 or sample['recipe'] in families:continue
            store=Artifacts(sample['store'],create=False)
            accepted=json.loads(store.path(sample['native_result']).read_bytes());store.verify(sample['native_result'])
            role=sample['bundle_role'];descriptor=accepted['output_artifacts'][role];store.verify(descriptor['sha256'])
            blob=store.path(descriptor['sha256']).read_bytes();assert len(blob)==descriptor['size_bytes']
            sources=ReadBundle(blob,accepted['result']['records']['bundles'][role])
            pin=accepted['output_artifacts']['report'];store.verify(pin['sha256']);report=json.loads(store.path(pin['sha256']).read_bytes())
            bound=BindNativeEvidence(accepted,sample['native_result'],report,pin,role,sources)
            for archive in archives:
                name=archive['file'];raw=sources[name];assert sha256(raw).hexdigest()==archive['source_sha256']
                path=directory/(str(len(rows))+'.SLDPRT');path.write_bytes(raw)
                rows.append({'key':corpus['run']+':'+sample['identity']+':'+name,'run':corpus['run'],'recipe':sample['recipe'],'file':name,'path':str(path),'source_sha256':archive['source_sha256'],'original_neutral_sha256':archive.get('neutral_sha256'),'native_evidence':bound[name],'genuine_unknown_control':control})
            if control:controls.append(sample['identity']);selected+=1;families.add(sample['recipe'])
    assert len(rows)==64 and len(controls)==2 and len({r['key'] for r in rows})==64
    return rows
