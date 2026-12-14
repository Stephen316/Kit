import json,shutil,sqlite3,subprocess,sys,time
from hashlib import sha256
from pathlib import Path
root=Path(sys.argv[1]).resolve();original=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve()
marker=root/'.PrivateFailureCacheProof.json'
assert marker.is_file() and not (root/'.git').exists(),'a marked private non-git source copy is required'
source_identity=json.loads(marker.read_text(encoding='utf-8'))
assert source_identity['root']==str(root) and source_identity['revision']==sys.argv[4],'private source identity differs'
assert out!=original and not out.is_relative_to(original) and not original.is_relative_to(out),'proof output must be separate from original store'
assert not out.exists(),'use an unused proof output'
out.mkdir(parents=True)
sys.path[:0]=[str(root/'re/automation'),str(root/'src')]
from Ledger import Ledger
from FailureRecovery.CaptureSeal import SealCapture,TreePins
from Pilot.PilotConfig import PilotConfig
from InferenceGrid.Authoring.AuthorConfig import AddDecode
from Records import read_record,digest
from Sessions import write_private
store=out/'Store';store.mkdir(exist_ok=True)
assert not (store/'ledger.sqlite3').exists(),'use an unused proof output'
original_store_before=digest(TreePins(original))
source=sqlite3.connect(f'file:{original.as_posix()}/ledger.sqlite3?mode=ro&immutable=1',uri=True);target=sqlite3.connect(store/'ledger.sqlite3');source.backup(target);target.close();source.close();shutil.copytree(original/'objects',store/'objects')
with Ledger(store) as ledger:
 original_job_counts={row[0]:row[1] for row in ledger.db.execute("SELECT kind,COUNT(*) FROM jobs WHERE kind!='catalogue.decode' GROUP BY kind")}
 candidates=ledger.db.execute("SELECT id,definition,result FROM jobs WHERE kind='catalogue.decode' AND state='completed' ORDER BY id").fetchall()
 selected=[]
 for row in candidates:
  saved=read_record(ledger.objects.path(row['result']));samples=saved['result']['records'].get('samples',[])
  if samples and all(sample.get('neutral_sha256') and sample.get('unresolved') for sample in samples):selected.append(row)
 assert selected,'current store has no fully parsed unresolved bundle for cache reuse proof'
 chosen=next((x for x in selected if x['id']==sys.argv[5]),None) if len(sys.argv)>5 else selected[0];assert chosen is not None;original_job=json.loads(chosen['definition']);job={**original_job,'id':'cache-schema-proof:cold','tool_version':'cache-schema-proof:current','max_attempts':1}
 seal_pin=SealCapture(ledger,root,job);seal=read_record(ledger.objects.path(seal_pin));ledger.submit(job);ledger.db.execute('INSERT INTO failure_replay_jobs VALUES (?,?)',(job['id'],seal_pin))
capture=Path(seal['directory']).parent
before={'original_store':original_store_before,'original_capture':digest(TreePins(capture))}
config,_,_=PilotConfig(out,root,1);AddDecode(out,root,config)
controller=[sys.executable,'-B',str(root/'re/automation/Controller.py'),'--store',str(store)]
supervisor=[sys.executable,'-B',str(root/'re/automation/Supervisor.py'),'--config',str(config),'run','--idle-seconds','1','--max-seconds','150']
receipt={'schema':1,'source_store_decode_jobs':len(candidates),'eligible_parsed_unresolved_bundles':len(selected),'original_decode_job':chosen['id'],'runtime_source':source_identity['revision'],'private_source':source_identity,'seal':seal_pin,'seal_schema':seal['schema'],'captured_dependencies':len(seal['capture_validator_pins']),'native_jobs_enqueued':0,'phases':{},'before':before}
def run(command,label,success=True):
 write_private(out/'Progress.json',receipt);started=time.monotonic();result=subprocess.run(command,capture_output=True,text=True,timeout=200);(out/(label+'.stdout')).write_text(result.stdout,encoding='utf-8');(out/(label+'.stderr')).write_text(result.stderr,encoding='utf-8');assert (result.returncode==0)==success,(label,result.stderr);return {'exit_status':result.returncode,'seconds':time.monotonic()-started,'stdout_sha256':sha256(result.stdout.encode()).hexdigest(),'stderr_sha256':sha256(result.stderr.encode()).hexdigest(),'stdout':result.stdout,'stderr':result.stderr}
def collect(identity):
 with Ledger(store) as ledger:
  row=ledger.db.execute('SELECT state,result,receipt FROM jobs WHERE id=?',(identity,)).fetchone();assert row['state']=='completed',dict(row);accepted=read_record(ledger.objects.path(row['result']));record=accepted['result']['records'];assert record['status']=='decode_unresolved';assert record['portable_complete'] is False
  for role,item in accepted['output_artifacts'].items():
   assert role.startswith('research.partial-neutral.');assert ledger.objects.verify(item['sha256'])==item['size_bytes'];envelope=json.loads(ledger.objects.path(item['sha256']).read_bytes());assert envelope['artifact_kind']=='research.partial-neutral';assert envelope['portable_complete'] is False;assert envelope['native_acceptance']=='not_established';assert sha256(envelope['neutral_json'].encode()).hexdigest()==envelope['neutral_sha256'];assert json.loads(envelope['neutral_json'])['source']['sha256']==envelope['source_sha256'];assert 'features' not in envelope
  return {'job':identity,'result':row['result'],'receipt':row['receipt'],'status':record['status'],'samples':len(record['samples']),'issues':sum(len(x.get('unresolved',[])) for x in record['samples']),'cache':record['failure_cache'],'artifacts':len(accepted['output_artifacts']),'cluster':next(iter(record['samples'][0].get('failure_clusters',[])),None)}
def submit_fault(identity,pin):
 with Ledger(store) as ledger:
  fault={**job,'id':identity};ledger.submit(fault);ledger.db.execute('INSERT INTO failure_replay_jobs VALUES (?,?)',(identity,pin))
def failed(identity,reason):
 with Ledger(store) as ledger:
  row=ledger.db.execute('SELECT state,result,receipt,attempts FROM jobs WHERE id=?',(identity,)).fetchone();assert row['state']=='failed' and row['attempts']==1,dict(row);result=read_record(ledger.objects.path(row['result']));assert reason in result['stderr_tail'],result;assert not result.get('output_artifacts');return {**dict(row),'reason':reason,'published_artifacts':0}
receipt['phases']['cold_process']=run(supervisor,'Cold');receipt['phases']['cold']=collect(job['id']);expected_samples=receipt['phases']['cold']['samples'];expected_issues=receipt['phases']['cold']['issues'];assert expected_samples>0 and expected_issues>0;print('schema2cold done',flush=True)
warm={**job,'id':'cache-schema-proof:warm'}
with Ledger(store) as ledger:
 ledger.submit(warm);ledger.db.execute('INSERT INTO failure_replay_jobs VALUES (?,?)',(warm['id'],seal_pin))
receipt['phases']['warm_process']=run(supervisor,'Warm');receipt['phases']['warm']=collect(warm['id']);assert receipt['phases']['warm']['cache']['public_decode_document']=={'hits':expected_samples,'misses':0};assert receipt['phases']['warm']['cache']['research_evidence']=={'hits':expected_samples,'misses':0};assert receipt['phases']['warm']['issues']==receipt['phases']['cold']['issues']==expected_issues
receipt['after']={'original_store':digest(TreePins(original)),'original_capture':digest(TreePins(capture))};assert receipt['before']==receipt['after'];receipt['script_sha256']=sha256(Path(__file__).read_bytes()).hexdigest();receipt['checkpoint_provenance_artifact']=seal.get('checkpoint_provenance');receipt['scope']='positive legacy or reused-checkpoint compatibility on the declared selected bundle';write_private(out/'Receipt.json',receipt);print(json.dumps({'samples':expected_samples,'issues':expected_issues,'checkpoint':seal.get('checkpoint_provenance'),'unchanged':receipt['before']==receipt['after']}),flush=True)
