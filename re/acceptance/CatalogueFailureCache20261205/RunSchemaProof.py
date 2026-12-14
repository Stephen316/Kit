import json,shutil,sqlite3,subprocess,sys,time
from hashlib import sha256
from pathlib import Path
root=Path(sys.argv[1]).resolve();original=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve()
marker=root/'.PrivateFailureCacheProof.json'
assert marker.is_file() and not (root/'.git').exists(),'a marked private non-git source copy is required'
source_identity=json.loads(marker.read_text(encoding='utf-8'))
assert source_identity['root']==str(root) and source_identity['revision']=='2f4deceff3ac30f5663328b165cd82207fa660ca','private source identity differs'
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
 original_job=json.loads(ledger.db.execute("SELECT definition FROM jobs WHERE kind='catalogue.decode' ORDER BY id LIMIT 1").fetchone()[0]);job={**original_job,'id':'cache-schema-proof:cold','tool_version':'cache-schema-proof:current','max_attempts':1}
 seal_pin=SealCapture(ledger,root,job);seal=read_record(ledger.objects.path(seal_pin));ledger.submit(job);ledger.db.execute('INSERT INTO failure_replay_jobs VALUES (?,?)',(job['id'],seal_pin))
capture=Path(seal['directory']).parent
before={'original_store':original_store_before,'original_capture':digest(TreePins(capture))}
config,_,_=PilotConfig(out,root,1);AddDecode(out,root,config)
controller=[sys.executable,'-B',str(root/'re/automation/Controller.py'),'--store',str(store)]
supervisor=[sys.executable,'-B',str(root/'re/automation/Supervisor.py'),'--config',str(config),'run','--idle-seconds','1','--max-seconds','150']
receipt={'schema':1,'runtime_source':source_identity['revision'],'private_source':source_identity,'seal':seal_pin,'seal_schema':seal['schema'],'captured_dependencies':len(seal['capture_validator_pins']),'native_jobs_enqueued':0,'phases':{},'before':before}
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
receipt['phases']['cold_process']=run(supervisor,'Cold');receipt['phases']['cold']=collect(job['id']);print('schema2cold done',flush=True)
warm={**job,'id':'cache-schema-proof:warm'}
with Ledger(store) as ledger:
 ledger.submit(warm);ledger.db.execute('INSERT INTO failure_replay_jobs VALUES (?,?)',(warm['id'],seal_pin))
receipt['phases']['warm_process']=run(supervisor,'Warm');receipt['phases']['warm']=collect(warm['id']);assert receipt['phases']['warm']['cache']['public_decode_document']=={'hits':8,'misses':0};assert receipt['phases']['warm']['cache']['research_evidence']=={'hits':8,'misses':0};assert receipt['phases']['warm']['issues']==receipt['phases']['cold']['issues']==448
cluster=receipt['phases']['warm']['cluster'];receipt['phases']['unchanged']=run([*controller,'failure-replay','--cluster',cluster],'Unchanged');assert all(not x['jobs'] for x in json.loads(receipt['phases']['unchanged']['stdout'])['batches'])
sdk=root/'src/convert/__init__.py';sdk_previous=sdk.read_bytes();sdk.write_bytes(sdk_previous+b'\n# private sdk invalidation proof\n')
queued=run([*controller,'failure-replay','--cluster',cluster],'SdkRevision');ids=[j for b in json.loads(queued['stdout'])['batches'] for j in b['jobs']];assert len(ids)==1
receipt['phases']['sdk_queue']=queued;receipt['phases']['sdk_process']=run(supervisor,'SdkProcess');receipt['phases']['sdk']=collect(ids[0]);assert receipt['phases']['sdk']['cache']['public_decode_document']=={'hits':0,'misses':8};assert receipt['phases']['sdk']['cache']['research_evidence']=={'hits':0,'misses':8}
receipt['phases']['dedup']=run([*controller,'failure-replay','--cluster',cluster],'Dedup');assert all(b['deduplicated'] for b in json.loads(receipt['phases']['dedup']['stdout'])['batches'])
comparison=root/'re/automation/FailureRecovery/CompareDocument.py';comparison_previous=comparison.read_bytes();comparison.write_bytes(comparison_previous+b'\n# private comparison invalidation proof\n')
queued=run([*controller,'failure-replay','--cluster',receipt['phases']['sdk']['cluster']],'ComparisonRevision');ids=[j for b in json.loads(queued['stdout'])['batches'] for j in b['jobs']];assert len(ids)==1
receipt['phases']['comparison_queue']=queued;receipt['phases']['comparison_process']=run(supervisor,'ComparisonProcess');receipt['phases']['comparison']=collect(ids[0]);assert receipt['phases']['comparison']['cache']['public_decode_document']=={'hits':8,'misses':0};assert receipt['phases']['comparison']['cache']['research_evidence']=={'hits':0,'misses':8}
sdk.write_bytes(sdk_previous);comparison.write_bytes(comparison_previous)
if len(sys.argv)>4:
 from hashlib import sha1
 candidate=Path(sys.argv[4]).resolve();candidate_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=candidate,text=True).strip();assert candidate_revision=='8459afb9b1fa97f587efb5392ebbd47a97a4fbbb'
 assert not subprocess.check_output(['git','status','--porcelain','--','src'],cwd=candidate,text=True).strip(),'candidate sdk must be clean'
 write_private(out/'Progress.json',receipt);candidate_copy=out/'CandidateSource';candidate_copy.mkdir();sdk_manifest=[]
 for entry in subprocess.check_output(['git','ls-files','--stage','-z','--','src'],cwd=candidate).decode().split('\0'):
  if not entry:continue
  metadata,name=entry.split('\t',1);mode,pin,stage=metadata.split();assert stage=='0' and mode in {'100644','100755'};source_file=candidate/name;assert not source_file.is_symlink() and source_file.resolve().is_relative_to(candidate);raw=source_file.read_bytes();assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,(name,'candidate file differs from tracked source');destination=candidate_copy/name;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(raw);sdk_manifest.append({'path':name,'git_blob':pin,'sha256':sha256(raw).hexdigest()})
 assert sdk_manifest;write_private(out/'CandidateSdkManifest.json',sdk_manifest)
 baseline_src=out/'BaselineSource';(root/'src').rename(baseline_src);shutil.copytree(candidate_copy/'src',root/'src')
 try:
  queued=run([*controller,'failure-replay','--cluster',cluster],'ActualSdkRevision');ids=[j for b in json.loads(queued['stdout'])['batches'] for j in b['jobs']];assert len(ids)==1
  receipt['phases']['actual_sdk_queue']=queued;receipt['phases']['actual_sdk_process']=run(supervisor,'ActualSdkProcess');receipt['phases']['actual_sdk']=collect(ids[0]);receipt['phases']['actual_sdk']['sdk_revision']=candidate_revision;receipt['phases']['actual_sdk']['sdk_manifest_sha256']=digest(sdk_manifest);assert receipt['phases']['actual_sdk']['cache']['public_decode_document']=={'hits':0,'misses':8};assert receipt['phases']['actual_sdk']['cache']['research_evidence']=={'hits':0,'misses':8}
 finally:
  (root/'src').rename(out/'ReplayedCandidateSource');baseline_src.rename(root/'src')
spec=root/'re/automation/FeatureRecipeSpecs.json';previous=spec.read_bytes();spec.write_bytes(previous+b'\n')
try:
 receipt['phases']['spec_refusal']=run([*controller,'failure-replay','--cluster',cluster],'SpecRefusal',False);assert 'canonical native validator, specification or control differs from captured source pins' in receipt['phases']['spec_refusal']['stderr']
finally:spec.write_bytes(previous)
custom_value=read_record(config);custom_value['state']=str(out/'CustomLayout/State');custom_config=out/'CustomSupervisor.json';write_private(custom_config,custom_value)
custom_supervisor=[sys.executable,'-B',str(root/'re/automation/Supervisor.py'),'--config',str(custom_config),'run','--idle-seconds','1','--max-seconds','150']
with Ledger(store) as ledger:ledger.submit({**job,'id':'cache-schema-proof:custom-layout'})
receipt['phases']['custom_process']=run(custom_supervisor,'CustomLayout');receipt['phases']['custom_layout']=collect('cache-schema-proof:custom-layout');assert receipt['phases']['custom_layout']['cache']['available'] is False;assert receipt['phases']['custom_layout']['issues']==448
submit_fault('failure-replay:custom-layout',seal_pin);receipt['phases']['custom_sealed_process']=run(custom_supervisor,'CustomSealed');receipt['phases']['custom_sealed_refusal']=failed('failure-replay:custom-layout','sealed replay requires its authenticated co-located controller cache store')
with Ledger(store) as ledger:
 old=ledger.objects.put_record({**seal,'schema':1})
submit_fault('cache-schema-proof:old-seal',old);receipt['phases']['old_seal_process']=run(supervisor,'OldSeal');receipt['phases']['old_seal_refusal']=failed('cache-schema-proof:old-seal','native capture seal predates captured validator-source binding')
with Ledger(store) as ledger:ledger.db.execute('UPDATE jobs SET fingerprint=? WHERE id=?',('0'*64,seal['capture_job']))
submit_fault('cache-schema-proof:changed-capture',seal_pin);receipt['phases']['capture_fault_process']=run(supervisor,'CaptureFault');receipt['phases']['capture_refusal']=failed('cache-schema-proof:changed-capture','native capture controller identity changed after sealing')
with Ledger(store) as ledger:
 ledger.db.execute('UPDATE jobs SET fingerprint=? WHERE id=?',(seal['capture_fingerprint'],seal['capture_job']));accepted=read_record(ledger.objects.path(seal['capture_result']));modified=ledger.objects.put_record({**accepted,'fault_injection':'changed staged accepted metadata; old seal must refuse'});ledger.db.execute('UPDATE jobs SET result=? WHERE id=?',(modified,seal['capture_job']))
submit_fault('cache-schema-proof:changed-staged',seal_pin);receipt['phases']['staged_fault_process']=run(supervisor,'StagedFault');receipt['phases']['staged_refusal']=failed('cache-schema-proof:changed-staged','staged replay artifacts differ from their native capture seal')
assert collect(job['id'])['issues']==448 and collect(warm['id'])['issues']==448
with Ledger(store) as ledger:
 final_job_counts={row[0]:row[1] for row in ledger.db.execute("SELECT kind,COUNT(*) FROM jobs WHERE kind!='catalogue.decode' GROUP BY kind")};assert original_job_counts==final_job_counts;receipt['non_decode_job_counts_before']=original_job_counts;receipt['non_decode_job_counts_after']=final_job_counts
receipt['after']={'original_store':digest(TreePins(original)),'original_capture':digest(TreePins(capture))};assert receipt['before']==receipt['after'];receipt['source_capture_seal_sha256']=sha256((root/'re/automation/FailureRecovery/CaptureSeal.py').read_bytes()).hexdigest();receipt['script_sha256']=sha256(Path(__file__).read_bytes()).hexdigest();write_private(out/'Receipt.json',receipt);shutil.copy2(store/'objects'/seal_pin[:2]/seal_pin,out/'Seal.json');print(json.dumps({'receipt':str(out/'Receipt.json'),'cold':receipt['phases']['cold']['cache'],'warm':receipt['phases']['warm']['cache'],'captured_dependencies':receipt['captured_dependencies'],'original_unchanged':receipt['before']==receipt['after']}),flush=True)
