import argparse,json,sqlite3,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'re/automation'))
from Artifacts import Artifacts

def record(objects,pin):
    objects.verify(pin)
    return json.loads(objects.path(pin).read_bytes())

def read_corpus(run):
    run=Path(run).resolve(strict=True);store=run/'Store';database=store/'ledger.sqlite3'
    wal=Path(str(database)+'-wal')
    if wal.exists() and wal.stat().st_size:raise ValueError('active WAL is not an immutable corpus')
    before=sha256(database.read_bytes()).hexdigest();raw=(run/'CatalogueResult.json').read_bytes();report=json.loads(raw)
    assert report['portable_complete'] is False
    assert report['native_verified_samples']==len(report['samples'])
    db=sqlite3.connect('file:'+database.as_posix()+'?mode=ro&immutable=1',uri=True);db.row_factory=sqlite3.Row;objects=Artifacts(store,create=False);samples=[];cached={}
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='failure_cache'").fetchone():
        for row in db.execute("SELECT artifact,input_sha256 FROM failure_cache WHERE stage='public_decode_document'"):
            value=record(objects,row['artifact']);neutral=value['payload'].get('neutral')
            if neutral is not None:
                digest=sha256(neutral.encode()).hexdigest();assert value['payload']['document']['neutral_sha256']==digest
                cached[(row['input_sha256'],digest)]=(json.loads(neutral),row['artifact'])
    for identity,sample in sorted(report['samples'].items()):
        assert sample['native_verified'] is True and sample['status']=='decode_unresolved'
        decoded,=[job for job in sample['jobs'] if job['kind']=='catalogue.decode'];assert decoded['state']=='completed'
        row=db.execute('SELECT definition,result FROM jobs WHERE id=?',(decoded['id'],)).fetchone();assert row['result']==decoded['result'];definition=json.loads(row['definition']);value=record(objects,row['result']);archives=value['result']['records']['samples']
        bundle=definition['inputs']['bundle'];native=db.execute('SELECT state,result FROM jobs WHERE id=?',(bundle['dependency'],)).fetchone();assert native['state']=='completed';accepted=record(objects,native['result']);assert accepted['result']['outcome']=='completed'
        case_rows=[x for x in accepted['result']['records']['cases'].values() if x.get('bundle_artifact')==bundle['artifact']];assert len(case_rows)==1
        samples.append({'recipe':case_rows[0]['case']['recipe'],'identity':identity,'store':str(store),'decode_job':decoded['id'],'decode_result':decoded['result'],'native_result':native['result'],'bundle_role':bundle['artifact'],'archives':archives})
    db.close();assert sha256(database.read_bytes()).hexdigest()==before
    return {'run':run.parent.name if run.name=='Catalogue' else run.name,'run_path':str(run),'result_sha256':sha256(raw).hexdigest(),'database_sha256':before,'samples':samples,'cached':cached}

def summarize(corpora):
    reasons=Counter();owners=Counter();diagnostics=Counter();absent=[];total=0;rows=[]
    for corpus in corpora:
        for sample in corpus['samples']:
            for archive in sample['archives']:
                total+=1;issues=archive.get('unresolved',[]);reasons.update(x['reason'] for x in issues);names={x['path'].removesuffix('/name'):x.get('name') for x in (archive.get('native_source_evidence') or {}).get('comparisons',[]) if 'name' in x};cached=corpus['cached'].get((archive['source_sha256'],archive.get('neutral_sha256')))
                for issue in issues:
                    if issue['reason']=='native_only_record':owners[names.get(issue['path'].removesuffix('/definition'),issue['path'])]+=1
                if cached:
                    document,pin=cached
                    diagnostics.update(x['code'] for x in document.get('diagnostics',{}).get('$tuple',[]))
                    for index,feature in enumerate(document.get('feature_timeline',{}).get('$tuple',[])):
                        attrs=feature.get('attributes',{})
                        if attrs.get('end_condition')=='native:None' and attrs.get('termination_code') is None and feature.get('definition',{}).get('$type')=='ChamferFeature':absent.append({'run':corpus['run'],'sample':sample['identity'],'file':archive['file'],'source_sha256':archive['source_sha256'],'cache_artifact':pin,'path':f'/feature_timeline/$tuple/{index}/attributes/end_condition','value':'native:None','feature':feature['name'],'confidence':'confirmed','subject':'own projection defect not native grammar'})
                rows.append({'run':corpus['run'],'sample':sample['identity'],'file':archive['file'],'source_sha256':archive['source_sha256'],'neutral_sha256':archive.get('neutral_sha256'),'decode_result':sample['decode_result'],'reasons':dict(Counter(x['reason'] for x in issues))})
    return {'schema':1,'native_verified_samples':sum(len(c['samples']) for c in corpora),'archives':total,'portable_complete':False,'native_oracle_used':False,'classification_only':True,'unresolved':dict(sorted(reasons.items())),'native_only_labels_or_paths':dict(sorted(owners.items())),'observed_cached_diagnostic_codes':dict(diagnostics),'confirmed_manufactured_absent_metadata':absent,'runs':[{k:c[k] for k in ['run','result_sha256','database_sha256']} for c in corpora],'archives_index':rows}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',action='append',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();output=args.output.resolve();assert not output.exists();assert all(not output.is_relative_to(p.resolve()) for p in args.run);value=summarize([read_corpus(p) for p in args.run]);output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps({'samples':value['native_verified_samples'],'archives':value['archives'],'confirmed_absent_metadata':len(value['confirmed_manufactured_absent_metadata'])}))
