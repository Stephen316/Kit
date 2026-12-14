import argparse,copy,json,sqlite3,subprocess,sys,time
from hashlib import sha256
from pathlib import Path
from Census import ROOT,read_corpus,record,summarize
from Artifacts import Artifacts
from InferenceGrid.Authoring.ReadNative import ReadBundle
from InferenceGrid.Authoring.ReadNativeEvidence import BindNativeEvidence
sys.path.insert(0,str(ROOT/'src'))
from convert.adapters.solidworks.Core.Adapter import SemanticShaTwo
from interchange import CadDocument


def build_inputs(corpora,output):
    inputs=[];rawdir=output/'Archives';rawdir.mkdir();seen=set()
    for corpus in corpora:
        controls=0;families=set()
        for sample in corpus['samples']:
            isnew=corpus['run']!='ContinuousCatalogue20261205'
            chosen=sample['archives'] if isnew else [a for a in sample['archives'] if any(x['reason']=='uninterpreted_native_code' for x in a.get('unresolved',[]))][:1]
            if not chosen or not isnew and (controls>=2 or sample['recipe'] in families):continue
            objects=Artifacts(sample['store'],create=False);accepted=record(objects,sample['native_result']);role=sample['bundle_role'];descriptor=accepted['output_artifacts'][role];objects.verify(descriptor['sha256']);blob=objects.path(descriptor['sha256']).read_bytes();assert len(blob)==descriptor['size_bytes'];expected=accepted['result']['records']['bundles'][role];sources=ReadBundle(blob,expected);pin=accepted['output_artifacts']['report'];report=record(objects,pin['sha256']);bound=BindNativeEvidence(accepted,sample['native_result'],report,pin,role,sources)
            for archive in chosen:
                name=archive['file'];raw=sources[name];assert sha256(raw).hexdigest()==archive['source_sha256'];key=corpus['run']+':'+sample['identity']+':'+name;assert key not in seen;seen.add(key);path=rawdir/(str(len(inputs))+'.SLDPRT');path.write_bytes(raw);inputs.append({'key':key,'run':corpus['run'],'file':name,'path':str(path),'source_sha256':archive['source_sha256'],'original_neutral_sha256':archive.get('neutral_sha256'),'native_evidence':bound[name]})
            if not isnew:controls+=1;families.add(sample['recipe'])
    assert inputs and sum(x['run']=='ContinuousCatalogue20261205' for x in inputs)==2
    return inputs

def execute(root,manifest,directory,label,output):
    command=[sys.executable,'-B',str(Path(__file__).with_name('ReadSdk.py')),str(root),str(manifest),str(directory)];began=time.monotonic();result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=420);(output/(label+'.stdout')).write_text(result.stdout,encoding='utf-8');(output/(label+'.stderr')).write_text(result.stderr,encoding='utf-8');assert result.returncode==0,(label,result.stdout[-2000:],result.stderr[-2000:]);print(label+' SDK passed',flush=True);return {'exit_code':0,'seconds':time.monotonic()-began,'command':command}

def check_outputs(inputs,before,after):
    assert len(inputs)==len(before)==len(after);fixed=[];unchanged=[];preserved_unknown=[]
    for source,old,new in zip(inputs,before,after):
        assert source['key']==old['key']==new['key'];assert old['neutral_sha256']==source['original_neutral_sha256'];first=json.loads(Path(old['neutral_file']).read_bytes());expected=copy.deepcopy(first);second=json.loads(Path(new['neutral_file']).read_bytes());paths=[]
        for index,feature in enumerate(expected['feature_timeline']['$tuple']):
            attrs=feature.get('attributes',{})
            if attrs.get('end_condition')=='native:None' and attrs.get('termination_code') is None and feature.get('definition',{}).get('$type')=='ChamferFeature':
                del attrs['end_condition'];paths.append(f'/feature_timeline/$tuple/{index}/attributes/end_condition')
        hashkey='solidworks_source_semantic_sha256'
        oldhash=SemanticShaTwo(CadDocument.from_json(json.dumps(first)))
        newhash=SemanticShaTwo(CadDocument.from_json(json.dumps(second)))
        expectedhash=SemanticShaTwo(CadDocument.from_json(json.dumps(expected)))
        assert first['metadata'][hashkey]==oldhash,('baseline semantic fingerprint',source['key'])
        assert second['metadata'][hashkey]==newhash==expectedhash,('candidate semantic fingerprint',source['key'])
        expected['metadata'][hashkey]=expectedhash
        assert expected==second,source['key'];oldissues={json.dumps(x,sort_keys=True) for x in old['unresolved']};newissues={json.dumps(x,sort_keys=True) for x in new['unresolved']};drops={json.dumps({'path':p,'reason':'uninterpreted_native_code','value':'native:None'},sort_keys=True) for p in paths};assert oldissues-newissues==drops,(source['key'],oldissues-newissues,drops);assert not newissues-oldissues;assert new['report']['portable_complete'] is False and new['report']['status']=='unresolved';assert new['report']['native_source_evidence']==old['report']['native_source_evidence'];row={'key':source['key'],'source_sha256':source['source_sha256'],'before_neutral_sha256':old['neutral_sha256'],'after_neutral_sha256':new['neutral_sha256'],'removed_only_manufactured_metadata_paths':paths,'unresolved_before':len(old['unresolved']),'unresolved_after':len(new['unresolved']),'all_other_document_fields_identical':True,'native_comparisons_identical':True,'canonical_semantic_fingerprint':{'before':oldhash,'after':newhash,'expected_from_only_metadata_repair':expectedhash}}
        if paths:fixed.append(row)
        else:unchanged.append(row)
        if source['run']=='ContinuousCatalogue20261205':
            genuine=[x for x in old['unresolved'] if x['reason']=='uninterpreted_native_code'];assert genuine and all(json.dumps(x,sort_keys=True) in newissues for x in genuine);preserved_unknown.append({'key':source['key'],'unknowns':genuine})
    assert len(fixed)==16 and len(unchanged)==22 and len(preserved_unknown)==2
    return {'fixed_archives':fixed,'unchanged_controls':unchanged,'genuine_unknown_controls':preserved_unknown,'all_other_unresolved_findings_preserved':True,'portable_complete':False}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',action='append',type=Path,required=True);parser.add_argument('--baseline-root',type=Path,required=True);parser.add_argument('--baseline-revision');parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();output=args.output.resolve();assert not output.exists();assert not output.is_relative_to(ROOT) and not output.is_relative_to(args.baseline_root.resolve());assert all(not output.is_relative_to(p.resolve()) for p in args.run);output.mkdir(parents=True);began=time.monotonic();corpora=[read_corpus(p) for p in args.run];census=summarize(corpora);(output/'Census.json').write_text(json.dumps(census,indent=2)+'\n');print('census '+str(census['archives'])+' archives',flush=True);inputs=build_inputs(corpora,output);manifest=output/'Inputs.json';manifest.write_text(json.dumps({'inputs':inputs}));before=execute(args.baseline_root,manifest,output/'Baseline','Baseline',output);baseline_pin=None
    if args.baseline_revision:
        baseline_pin=json.loads((args.baseline_root/'.SdkBaseline.json').read_bytes());assert baseline_pin['revision']==args.baseline_revision;observed=json.loads((output/'Baseline/SdkSources.json').read_bytes());assert all(baseline_pin['files'].get(x['path'])==x['sha256'] for x in observed['files'])
    after=execute(ROOT,manifest,output/'Candidate','Candidate',output);checked=check_outputs(inputs,json.loads((output/'Baseline/Results.json').read_bytes()),json.loads((output/'Candidate/Results.json').read_bytes()));preservation=[]
    for c in corpora:
        path=Path(c['run_path']);assert sha256((path/'Store/ledger.sqlite3').read_bytes()).hexdigest()==c['database_sha256'];assert sha256((path/'CatalogueResult.json').read_bytes()).hexdigest()==c['result_sha256'];preservation.append({k:c[k] for k in ['run','database_sha256','result_sha256']})
    sources={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in [ROOT/'src/convert/adapters/solidworks/Core/Adapter.py',ROOT/'src/convert/adapters/solidworks/Core/Extrusion/ReadLengthAttrs.py',*Path(__file__).parent.glob('*.py')]};receipt={'schema':1,'baseline_revision':args.baseline_revision or subprocess.check_output(['git','rev-parse','HEAD'],cwd=args.baseline_root,text=True).strip(),'candidate_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'census_samples':census['native_verified_samples'],'census_archives':census['archives'],'before_sdk':before,'after_sdk':after,'sources':sources,'checks':checked,'originals_unchanged':preservation,'native_oracle_used':False,'native_jobs_enqueued':0,'seconds':time.monotonic()-began};(output/'Receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'fixed':len(checked['fixed_archives']),'unchanged':len(checked['unchanged_controls']),'genuine_unknown_controls':len(checked['genuine_unknown_controls']),'seconds':receipt['seconds']}))

if __name__=='__main__':main()
