import argparse
import dataclasses
import json
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT/'src'),str(ROOT/'re/automation'),str(ROOT/'re/automation/Acceptance/CatalogueDecoderRootCauses')]
from Census import read_corpus, record, summarize
from Artifacts import Artifacts
from FailureRecovery.Fingerprints import SourceFingerprint
from FailureRecovery.PublicDocument import PublicDocument
from FailureRecovery.CompareDocument import CompareDocument
from InferenceGrid.Authoring.ReadNative import ReadBundle
from InferenceGrid.Authoring.ReadNativeEvidence import BindNativeEvidence
from ReaderEvidence import reader_evidence

class TraceOwner:
    def __init__(self):
        self.rows=[]
    def profile(self,frame,event,result):
        if event!='return':return
        scope=frame.f_locals
        if frame.f_code.co_filename!=str(ROOT/'src/convert/adapters/solidworks/Core/Native.py') and not frame.f_code.co_filename.endswith('Core\\Inch\\BindInch.py') and not frame.f_code.co_filename.endswith('Core/Inch/BindInch.py'):return
        if frame.f_code.co_name=='BuildNativeList':
            self.rows.append({'stage':'owner_rosters','owners':[{'id':feature.object_id,'name':feature.name,'kind':feature.kind,'record':dataclasses.asdict(scope['RecordById'][feature.object_id]) if feature.object_id in scope['RecordById'] else None,'same_name_scalars':[dataclasses.asdict(value) for value in scope['ScalarOwner'].get(feature.object_id,()) if value.name=='D1']} for feature in scope['XmlFeatures'] if feature.name in {'RecipeFeature','RecipeProfile'}]})
        elif frame.f_code.co_name=='BindInch' and scope['Dimension'].name=='D1':
            self.rows.append({'stage':'inch_binding','dimension':dataclasses.asdict(scope['Dimension']),'decimals':scope['Decimals'],'named_scalars':[dataclasses.asdict(value) for value in scope['ScalarsByName'].get('D1',())],'result':dataclasses.asdict(result)})

def diagnose(run,output):
    began=time.monotonic();run=run.resolve(strict=True);output=output.resolve()
    assert not output.exists() and not output.is_relative_to(run) and not output.is_relative_to(ROOT)
    output.mkdir(parents=True);corpus=read_corpus(run);census=summarize([corpus]);assert census['archives']==20 and census['native_verified_samples']==4
    pins=SourceFingerprint(ROOT,'public_decode_document');rows=[]
    for sample in corpus['samples']:
        objects=Artifacts(sample['store'],create=False);accepted=record(objects,sample['native_result']);role=sample['bundle_role'];descriptor=accepted['output_artifacts'][role];objects.verify(descriptor['sha256']);blob=objects.path(descriptor['sha256']).read_bytes();assert len(blob)==descriptor['size_bytes'];sources=ReadBundle(blob,accepted['result']['records']['bundles'][role]);report_pin=accepted['output_artifacts']['report'];native_report=record(objects,report_pin['sha256']);bound=BindNativeEvidence(accepted,sample['native_result'],native_report,report_pin,role,sources)
        for archive in sample['archives']:
            name=archive['file'];raw=sources[name];assert sha256(raw).hexdigest()==archive['source_sha256'];trace=TraceOwner()
            if 'units-inch' in name:
                assert sys.getprofile() is None
                sys.setprofile(trace.profile)
            try: public,neutral=PublicDocument(raw,'solidworks')
            finally: sys.setprofile(None)
            assert public['status']=='parsed' and public['deterministic'] and public['neutral_sha256']==archive['neutral_sha256']
            document=json.loads(neutral);evidence=reader_evidence(document,native_evidence=bound[name])
            compared=CompareDocument(raw,public,neutral,bound[name]);assert compared['status']=='unresolved' and compared['portable_complete'] is False;assert compared['unresolved']==archive['unresolved'];assert compared['native_source_evidence']==archive['native_source_evidence']
            parameters=[{'id':value['id'],'name':value['name'],'value':value['value'],'attributes':value['attributes']} for value in document['parameters']['$tuple'] if value['name']=='D1']
            unique={json.dumps(row,sort_keys=True):row for row in trace.rows}
            rows.append({'sample':sample['identity'],'file':name,'source_sha256':archive['source_sha256'],'neutral_sha256':public['neutral_sha256'],'original_neutral_identical':True,'unresolved_identical':True,'unresolved_counts':dict(Counter(value['reason'] for value in evidence['unresolved'])),'parameters':parameters,'owner_trace':list(unique.values()),'native_source_comparison':compared['native_source_evidence']})
            print('authenticated '+sample['identity']+' '+name,flush=True)
    assert SourceFingerprint(ROOT,'public_decode_document')==pins
    assert sha256((run/'Store/ledger.sqlite3').read_bytes()).hexdigest()==corpus['database_sha256'];assert sha256((run/'CatalogueResult.json').read_bytes()).hexdigest()==corpus['result_sha256']
    assert sum(row['unresolved_counts'].get('unresolved_inch_dimension',0) for row in rows)==8
    receipt={'schema':1,'executed_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),'sdk_source_sha256':pins['source_sha256'],'census':census,'archives':rows,'original_store_and_result_unchanged':True,'native_oracle_used':False,'native_jobs_enqueued':0,'decoder_rule_changed':False,'portable_complete':False,'seconds':time.monotonic()-began}
    (output/'Receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');(output/'SdkSources.json').write_text(json.dumps(pins,indent=2)+'\n');print(json.dumps({'archives':len(rows),'unresolved_inch_dimensions':8,'seconds':receipt['seconds']}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();diagnose(args.run,args.output)
