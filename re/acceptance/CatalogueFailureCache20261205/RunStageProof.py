import json,shutil,sqlite3,subprocess,sys,time
from pathlib import Path
root=Path(sys.argv[1]);out=Path(sys.argv[2]);original=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'re/automation'),str(root/'src')]
from Ledger import Ledger
from FailureRecovery.CaptureSeal import SealCapture,TreePins
from Records import digest
original_capture=Path('C:/Users/jdhar/Desktop/Kit-main/.rescratch/CD7/Programme/Catalogue/NativeAttempts/18ee2dfe29241ac4-9259b368/Capture')
before={'store':digest(TreePins(original)),'capture':digest(TreePins(original_capture))}
from Pilot.PilotConfig import PilotConfig
from InferenceGrid.Authoring.AuthorConfig import AddDecode
from Records import read_record
from Sessions import write_private
store=out/'Store';store.mkdir(exist_ok=True)
if not (store/'ledger.sqlite3').exists():
 src=sqlite3.connect(f'file:{original.as_posix()}/ledger.sqlite3?mode=ro',uri=True);dst=sqlite3.connect(store/'ledger.sqlite3');src.backup(dst);dst.close();src.close();shutil.copytree(original/'objects',store/'objects')
with Ledger(store) as ledger:
 old=json.loads(ledger.db.execute("SELECT definition FROM jobs WHERE kind='catalogue.decode' ORDER BY id LIMIT 1").fetchone()[0]);job={**old,'id':'cache-source-proof:first','tool_version':'cache-source-proof:initial','max_attempts':1}
 seal=SealCapture(ledger,root,job);ledger.submit(job);ledger.db.execute('INSERT OR REPLACE INTO failure_replay_jobs VALUES (?,?)',(job['id'],seal))
config,_,_=PilotConfig(out,root,1);AddDecode(out,root,config)
controller=[sys.executable,'-B',str(root/'re/automation/Controller.py'),'--store',str(store)]
supervisor=[sys.executable,'-B',str(root/'re/automation/Supervisor.py'),'--config',str(config),'run','--idle-seconds','1','--max-seconds','180']
def run(command,name):
 started=time.monotonic();result=subprocess.run(command,capture_output=True,text=True,timeout=240);(out/(name+'.stdout')).write_text(result.stdout,encoding='utf-8');(out/(name+'.stderr')).write_text(result.stderr,encoding='utf-8');assert result.returncode==0,(name,result.stderr);return {'seconds':time.monotonic()-started,'stdout_sha256':__import__('hashlib').sha256(result.stdout.encode()).hexdigest(),'result':result.stdout}
def sample(identity):
 with Ledger(store) as ledger:
  row=ledger.db.execute('SELECT state,result,receipt FROM jobs WHERE id=?',(identity,)).fetchone();assert row['state']=='completed',dict(row);accepted=read_record(ledger.objects.path(row['result']));d=accepted['result']['records'];return {'job':identity,'result':row['result'],'receipt':row['receipt'],'status':d['status'],'samples':len(d['samples']),'issues':sum(len(x.get('unresolved',[])) for x in d['samples']),'cache':d['failure_cache'],'artifacts':len(accepted['output_artifacts']),'clusters':d['samples'][0].get('failure_clusters',[])}
receipt={'source_runtime':'3698275','original_store':str(original),'seal':seal,'native_jobs_enqueued':0,'phases':{}}
receipt['phases']['cold_process']=run(supervisor,'Cold');receipt['phases']['cold']=sample(job['id']);print('cold done',flush=True)
with Ledger(store) as ledger:
 warm={**job,'id':'cache-source-proof:warm'};ledger.submit(warm);ledger.db.execute('INSERT INTO failure_replay_jobs VALUES (?,?)',(warm['id'],seal))
receipt['phases']['warm_process']=run(supervisor,'Warm');receipt['phases']['warm']=sample(warm['id']);assert receipt['phases']['warm']['cache']['public_decode_document']=={'hits':8,'misses':0};assert receipt['phases']['warm']['cache']['research_evidence']=={'hits':8,'misses':0}
with Ledger(store) as ledger: cluster=ledger.db.execute('SELECT cluster FROM failure_clusters ORDER BY cluster LIMIT 1').fetchone()[0]
receipt['phases']['unchanged']=run([*controller,'failure-replay','--cluster',cluster],'Unchanged');assert not any(x['jobs'] for x in json.loads(receipt['phases']['unchanged']['result'])['batches'])
source=root/'src/convert/__init__.py';source.write_bytes(source.read_bytes()+b'\n# private process proof of SDK revision invalidation\n')
queued=run([*controller,'failure-replay','--cluster',cluster],'SdkRevision');batches=json.loads(queued['result'])['batches'];ids=[identity for b in batches for identity in b['jobs']];assert len(ids)==1,queued
receipt['phases']['sdk_queue']=queued;receipt['phases']['sdk_process']=run(supervisor,'SdkProcess');receipt['phases']['sdk']=sample(ids[0]);assert receipt['phases']['sdk']['cache']['public_decode_document']=={'hits':0,'misses':8};assert receipt['phases']['sdk']['cache']['research_evidence']=={'hits':0,'misses':8};assert receipt['phases']['sdk']['status']=='decode_unresolved';print('sdk replay done',flush=True)
receipt['phases']['dedup']=run([*controller,'failure-replay','--cluster',cluster],'Dedup');assert all(b.get('deduplicated') is True for b in json.loads(receipt['phases']['dedup']['result'])['batches'])
comparison=root/'re/automation/FailureRecovery/CompareDocument.py';comparison.write_bytes(comparison.read_bytes()+b'\n# private comparison revision process proof\n')
new_cluster=receipt['phases']['sdk']['clusters'][0];queued=run([*controller,'failure-replay','--cluster',new_cluster],'ComparisonRevision');new_ids=[j for b in json.loads(queued['result'])['batches'] for j in b['jobs']];assert len(new_ids)==1
receipt['phases']['comparison_queue']=queued;receipt['phases']['comparison_process']=run(supervisor,'ComparisonProcess');receipt['phases']['comparison']=sample(new_ids[0]);assert receipt['phases']['comparison']['cache']['public_decode_document']=={'hits':8,'misses':0};assert receipt['phases']['comparison']['cache']['research_evidence']=={'hits':0,'misses':8}
with Ledger(store) as ledger:
 changed={**old,'id':'cache-source-proof:changed-dependency','tool_version':'cache-source-proof:invalid','max_attempts':1};ledger.submit(changed);ledger.db.execute('INSERT INTO failure_replay_jobs VALUES (?,?)',(changed['id'],seal));dependency=old['inputs']['bundle']['dependency'];ledger.db.execute("UPDATE jobs SET fingerprint=? WHERE id=?",('0'*64,dependency))
receipt['phases']['refusal_process']=run(supervisor,'Refusal')
with Ledger(store) as ledger:
 row=ledger.db.execute('SELECT state,reason FROM jobs WHERE id=?',(changed['id'],)).fetchone();receipt['phases']['refusal']=dict(row);assert row['state']=='failed';failure=read_record(ledger.objects.path(ledger.db.execute('SELECT result FROM jobs WHERE id=?',(changed['id'],)).fetchone()[0]));assert 'native capture controller identity changed after sealing' in failure['stderr_tail'];receipt['phases']['refusal']['result']=ledger.db.execute('SELECT result FROM jobs WHERE id=?',(changed['id'],)).fetchone()[0]
assert sample(job['id'])['status']=='decode_unresolved'
receipt['original_before']=before;receipt['original_after']={'store':digest(TreePins(original)),'capture':digest(TreePins(original_capture))};assert receipt['original_before']==receipt['original_after']
write_private(out/'Receipt.json',receipt);print(json.dumps({'receipt':str(out/'Receipt.json'),'cold':receipt['phases']['cold'],'sdk':receipt['phases']['sdk'],'refusal':receipt['phases']['refusal']},indent=2))
