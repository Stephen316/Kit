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
 chosen=selected[0];original_job=json.loads(chosen['definition']);job={**original_job,'id':'cache-schema-proof:cold','tool_version':'cache-schema-proof:current','max_attempts':1}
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
cluster=receipt['phases']['warm']['cluster'];receipt['phases']['unchanged']=run([*controller,'failure-replay','--cluster',cluster],'Unchanged');assert all(not x['jobs'] for x in json.loads(receipt['phases']['unchanged']['stdout'])['batches'])
sdk=root/'src/convert/__init__.py';sdk_previous=sdk.read_bytes();sdk.write_bytes(sdk_previous+b'\n# private sdk invalidation proof\n')
queued=run([*controller,'failure-replay','--cluster',cluster],'SdkRevision');ids=[j for b in json.loads(queued['stdout'])['batches'] for j in b['jobs']];assert len(ids)==1
receipt['phases']['sdk_queue']=queued;receipt['phases']['sdk_process']=run(supervisor,'SdkProcess');receipt['phases']['sdk']=collect(ids[0]);assert receipt['phases']['sdk']['cache']['public_decode_document']=={'hits':0,'misses':expected_samples};assert receipt['phases']['sdk']['cache']['research_evidence']=={'hits':0,'misses':expected_samples}
receipt['phases']['dedup']=run([*controller,'failure-replay','--cluster',cluster],'Dedup');assert all(b['deduplicated'] for b in json.loads(receipt['phases']['dedup']['stdout'])['batches'])
comparison=root/'re/automation/FailureRecovery/CompareDocument.py';comparison_previous=comparison.read_bytes();comparison.write_bytes(comparison_previous+b'\n# private comparison invalidation proof\n')
queued=run([*controller,'failure-replay','--cluster',receipt['phases']['sdk']['cluster']],'ComparisonRevision');ids=[j for b in json.loads(queued['stdout'])['batches'] for j in b['jobs']];assert len(ids)==1
receipt['phases']['comparison_queue']=queued;receipt['phases']['comparison_process']=run(supervisor,'ComparisonProcess');receipt['phases']['comparison']=collect(ids[0]);assert receipt['phases']['comparison']['cache']['public_decode_document']=={'hits':expected_samples,'misses':0};assert receipt['phases']['comparison']['cache']['research_evidence']=={'hits':0,'misses':expected_samples}
sdk.write_bytes(sdk_previous);comparison.write_bytes(comparison_previous)
spec=root/'re/automation/FeatureRecipeSpecs.json';previous=spec.read_bytes();spec.write_bytes(previous+b'\n')
try:
 receipt['phases']['spec_refusal']=run([*controller,'failure-replay','--cluster',cluster],'SpecRefusal',False);assert 'canonical native validator, specification or control differs from captured source pins' in receipt['phases']['spec_refusal']['stderr']
finally:spec.write_bytes(previous)
custom_value=read_record(config);custom_value['state']=str(out/'CustomLayout/State');custom_config=out/'CustomSupervisor.json';write_private(custom_config,custom_value)
custom_supervisor=[sys.executable,'-B',str(root/'re/automation/Supervisor.py'),'--config',str(custom_config),'run','--idle-seconds','1','--max-seconds','150']
with Ledger(store) as ledger:ledger.submit({**job,'id':'cache-schema-proof:custom-layout'})
receipt['phases']['custom_process']=run(custom_supervisor,'CustomLayout');receipt['phases']['custom_layout']=collect('cache-schema-proof:custom-layout');assert receipt['phases']['custom_layout']['cache']['available'] is False;assert receipt['phases']['custom_layout']['issues']==expected_issues
submit_fault('failure-replay:custom-layout',seal_pin);receipt['phases']['custom_sealed_process']=run(custom_supervisor,'CustomSealed');receipt['phases']['custom_sealed_refusal']=failed('failure-replay:custom-layout','sealed replay requires its authenticated co-located controller cache store')
if seal.get('checkpoint_provenance'):
 with Ledger(store) as ledger:
  proof=read_record(ledger.objects.path(seal['checkpoint_provenance']));changed=json.loads(json.dumps(proof));changed['binding']['execution']['fingerprint']='0'*64;bad_proof=ledger.objects.put_record(changed);bad_seal=ledger.objects.put_record({**seal,'checkpoint_provenance':bad_proof});missing='0'*64;assert not ledger.objects.path(missing).exists();missing_seal=ledger.objects.put_record({**seal,'checkpoint_provenance':missing})
 submit_fault('cache-schema-proof:checkpoint-mismatch',bad_seal);receipt['phases']['checkpoint_mismatch_process']=run(supervisor,'CheckpointMismatch');receipt['phases']['checkpoint_mismatch_refusal']=failed('cache-schema-proof:checkpoint-mismatch','sealed checkpoint provenance changed after validation')
 submit_fault('cache-schema-proof:checkpoint-missing',missing_seal);receipt['phases']['checkpoint_missing_process']=run(supervisor,'CheckpointMissing');receipt['phases']['checkpoint_missing_refusal']=failed('cache-schema-proof:checkpoint-missing','FileNotFoundError')
 with Ledger(store) as ledger:
  artifact=ledger.objects.path(seal['checkpoint_record']);assert artifact.resolve().is_relative_to(store.resolve());prior_raw=artifact.read_bytes();artifact.write_bytes(b'corrupted private checkpoint evidence')
 try:
  submit_fault('cache-schema-proof:checkpoint-corrupt',seal_pin);receipt['phases']['checkpoint_corrupt_process']=run(supervisor,'CheckpointCorrupt');receipt['phases']['checkpoint_corrupt_refusal']=failed('cache-schema-proof:checkpoint-corrupt','artifact integrity mismatch')
 finally:artifact.write_bytes(prior_raw)
 with Ledger(store) as ledger:
  accepted=read_record(ledger.objects.path(seal['capture_result']));altered=json.loads(json.dumps(accepted));next(x for x in altered['result']['records']['source_pins'] if x['path'].endswith('/DesktopCheckpoints.py'))['sha256']='0'*64;bad_capture=ledger.objects.put_record(altered);ledger.db.execute('UPDATE jobs SET result=? WHERE id=?',(bad_capture,seal['capture_job']))
 previous_comparison=comparison.read_bytes();comparison.write_bytes(previous_comparison+b'\n# private checkpoint producer refusal\n')
 try:
  receipt['phases']['checkpoint_producer_refusal']=run([*controller,'failure-replay','--cluster',cluster],'CheckpointProducer',False);assert 'native checkpoint producer differs from captured source pins' in receipt['phases']['checkpoint_producer_refusal']['stderr']
 finally:
  comparison.write_bytes(previous_comparison)
  with Ledger(store) as ledger:ledger.db.execute('UPDATE jobs SET result=? WHERE id=?',(seal['capture_result'],seal['capture_job']))
 receipt['checkpoint_provenance_artifact']=seal['checkpoint_provenance'];receipt['checkpoint_raw_artifact']=seal['checkpoint_record']
with Ledger(store) as ledger:
 old=ledger.objects.put_record({**seal,'schema':1})
submit_fault('cache-schema-proof:old-seal',old);receipt['phases']['old_seal_process']=run(supervisor,'OldSeal');receipt['phases']['old_seal_refusal']=failed('cache-schema-proof:old-seal','native capture seal predates captured validator-source binding')
with Ledger(store) as ledger:ledger.db.execute('UPDATE jobs SET fingerprint=? WHERE id=?',('0'*64,seal['capture_job']))
submit_fault('cache-schema-proof:changed-capture',seal_pin);receipt['phases']['capture_fault_process']=run(supervisor,'CaptureFault');receipt['phases']['capture_refusal']=failed('cache-schema-proof:changed-capture','native capture controller identity changed after sealing')
with Ledger(store) as ledger:
 ledger.db.execute('UPDATE jobs SET fingerprint=? WHERE id=?',(seal['capture_fingerprint'],seal['capture_job']));accepted=read_record(ledger.objects.path(seal['capture_result']));modified=ledger.objects.put_record({**accepted,'fault_injection':'changed staged accepted metadata; old seal must refuse'});ledger.db.execute('UPDATE jobs SET result=? WHERE id=?',(modified,seal['capture_job']))
submit_fault('cache-schema-proof:changed-staged',seal_pin);receipt['phases']['staged_fault_process']=run(supervisor,'StagedFault');receipt['phases']['staged_refusal']=failed('cache-schema-proof:changed-staged','staged replay artifacts differ from their native capture seal')
assert collect(job['id'])['issues']==expected_issues and collect(warm['id'])['issues']==expected_issues
with Ledger(store) as ledger:
 final_job_counts={row[0]:row[1] for row in ledger.db.execute("SELECT kind,COUNT(*) FROM jobs WHERE kind!='catalogue.decode' GROUP BY kind")};assert original_job_counts==final_job_counts;receipt['non_decode_job_counts_before']=original_job_counts;receipt['non_decode_job_counts_after']=final_job_counts
receipt['after']={'original_store':digest(TreePins(original)),'original_capture':digest(TreePins(capture))};assert receipt['before']==receipt['after'];receipt['source_capture_seal_sha256']=sha256((root/'re/automation/FailureRecovery/CaptureSeal.py').read_bytes()).hexdigest();receipt['script_sha256']=sha256(Path(__file__).read_bytes()).hexdigest();write_private(out/'Receipt.json',receipt);shutil.copy2(store/'objects'/seal_pin[:2]/seal_pin,out/'Seal.json');print(json.dumps({'receipt':str(out/'Receipt.json'),'cold':receipt['phases']['cold']['cache'],'warm':receipt['phases']['warm']['cache'],'captured_dependencies':receipt['captured_dependencies'],'original_unchanged':receipt['before']==receipt['after']}),flush=True)
