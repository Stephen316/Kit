import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(ROOT/'re/automation'),str(Path(__file__).parent.parent/'CatalogueDecoderRootCauses')]
from Census import read_corpus,summarize
from Inputs import BuildInputs


def Execute(root, manifest, directory, label, output):
    command=[sys.executable,'-B',str(Path(__file__).with_name('ReadSdk.py')),str(root),str(manifest),str(directory)]
    start=time.monotonic();result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=600)
    (output/(label+'.stdout.txt')).write_text(result.stdout,encoding='utf-8',newline='\n');(output/(label+'.stderr.txt')).write_text(result.stderr,encoding='utf-8',newline='\n')
    assert result.returncode==0,(label,result.stdout[-2000:],result.stderr[-2000:])
    return {'command':command,'exit_code':0,'seconds':time.monotonic()-start}


def Main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',action='append',type=Path,required=True);parser.add_argument('--baseline-root',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    output=args.output.resolve();assert not output.exists() and not output.is_relative_to(ROOT) and not output.is_relative_to(args.baseline_root.resolve()) and all(not output.is_relative_to(p.resolve()) for p in args.run)
    output.mkdir(parents=True);start=time.monotonic();corpora=[read_corpus(p) for p in args.run];census=summarize(corpora);(output/'Census.json').write_text(json.dumps(census,indent=2)+'\n',encoding='utf-8',newline='\n')
    inputs=BuildInputs(corpora,output);manifest=output/'Inputs.json';manifest.write_text(json.dumps({'inputs':inputs}),encoding='utf-8',newline='\n')
    before=Execute(args.baseline_root,manifest,output/'Baseline','Baseline',output);print('baseline SDK terminal',flush=True)
    baseline_pin=json.loads((args.baseline_root/'.SdkBaseline.json').read_bytes());assert baseline_pin['revision']=='fef053f7d7ff3f09fb457c9d734ae4b937fe6042'
    observed=json.loads((output/'Baseline/SdkSources.json').read_bytes());assert all(baseline_pin['files'].get(p['path'])==p['sha256'] for p in observed['files'])
    after=Execute(ROOT,manifest,output/'Candidate','Candidate',output);print('candidate SDK terminal',flush=True)
    old=json.loads((output/'Baseline/Results.json').read_bytes());new=json.loads((output/'Candidate/Results.json').read_bytes());assert len(inputs)==len(old)==len(new)==64
    checks=[];unknown=[];progress=[]
    for source,first,second in zip(inputs,old,new):
        assert source['key']==first['key']==second['key'];assert first['source_sha256']==second['source_sha256']==source['source_sha256']
        assert Path(first['neutral_file']).read_bytes()==Path(second['neutral_file']).read_bytes(),source['key']
        assert first['neutral_sha256']==second['neutral_sha256'] and first['semantic_sha256']==second['semantic_sha256']
        assert first['unresolved']==second['unresolved'] and first['report']==second['report'],source['key']
        if 'cold_status' in first['typed']:assert (first['typed']['cold_status'],first['typed'].get('cold_reason'))==(second['typed']['cold_status'],second['typed'].get('cold_reason'))
        checks.append({'key':source['key'],'source_sha256':source['source_sha256'],'neutral_sha256':second['neutral_sha256'],'semantic_sha256':second['semantic_sha256'],'whole_document_byte_identical':True,'all_unresolved_and_native_comparisons_identical':True})
        if second['typed'].get('point_distances',0)>first['typed'].get('point_distances',0):progress.append({'key':source['key'],'before':first['typed'],'after':second['typed']})
        if source['genuine_unknown_control']:
            findings=[f for f in first['unresolved'] if f['reason']=='uninterpreted_native_code'];assert findings;unknown.append({'key':source['key'],'findings':findings})
    assert len(unknown)==2 and progress
    command=[sys.executable,'-B',str(Path(__file__).with_name('Refusals.py')),str(ROOT),str(manifest),str(output/'Refusals.json')]
    result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=60)
    (output/'Refusals.stdout.txt').write_text(result.stdout,encoding='utf-8',newline='\n');(output/'Refusals.stderr.txt').write_text(result.stderr,encoding='utf-8',newline='\n');assert result.returncode==0,(result.stdout,result.stderr)
    refusals=json.loads((output/'Refusals.json').read_bytes());assert len(refusals['cases'])==6
    for corpus in corpora:
        path=Path(corpus['run_path']);assert hashlib.sha256((path/'Store/ledger.sqlite3').read_bytes()).hexdigest()==corpus['database_sha256'];assert hashlib.sha256((path/'CatalogueResult.json').read_bytes()).hexdigest()==corpus['result_sha256']
    receipt={'scope':'A08c-SketchG2','baseline_revision':baseline_pin['revision'],'candidate_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'baseline_sdk':before,'candidate_sdk':after,'checks':checks,'genuine_unknown_controls':unknown,'typed_progress':progress,'refusals':refusals,'source_corpora':[{k:c[k] for k in ('run','database_sha256','result_sha256')} for c in corpora],'native_executed':False,'originals_unchanged':True,'portable_complete':False,'seconds':time.monotonic()-start}
    (output/'Receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps({'archives':64,'typed_progress':len(progress),'genuine_unknown_controls':2,'seconds':receipt['seconds']}))


if __name__=='__main__':Main()
