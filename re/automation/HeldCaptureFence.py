# SPDX-License-Identifier: MIT
"""Persist a precharged one-attempt fence for catalogue capture claims."""
import json
import sqlite3
import subprocess
from hashlib import sha256
from pathlib import Path


def Installed(ledger):
    row = ledger.db.execute("SELECT value FROM settings WHERE key='held_capture_fence'").fetchone()
    if row is None:
        return False
    if row[0] != 1 or not ledger.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='held_capture_jobs'").fetchone():
        raise ValueError('invalid held capture fence')
    return True


def AssemblyRoster(db, run, policy):
    if read_stage(run).get("assembly_stage") is not True:
        raise ValueError("not a staged assembly")
    samples=json.loads((run/"AuthoringPlan.json").read_bytes())["samples"]
    groups=policy["jobs"]
    if (len(samples)!=4 or sorted(map(len,groups.values()))!=[1,1,2]
            or sorted(s for ids in groups.values() for s in ids)!=sorted(samples)):
        raise ValueError("assembly requires two components and two states")
    parent,=[job for job,ids in groups.items() if len(ids)==2]
    children=set(groups)-{parent}
    if db.execute("SELECT 1 FROM attempts LIMIT 1").fetchone():
        raise ValueError("assembly already attempted")
    for job,ids in groups.items():
        child=job in children
        row=db.execute("SELECT state,definition,attempts,kind FROM jobs WHERE id=?",(job,)).fetchone()
        if (not row or row[2] or row[3]!="capture.catalogue.solidworks.batch"
                or row[0]!=("waiting_evidence" if child else "waiting_application")
                or any(samples[s]["case"].get("document_kind","part")!=("assembly" if child else "part") for s in ids)):
            raise ValueError("assembly dependency roster changed")
        definition=json.loads(row[1])
        if definition["max_attempts"]!=1 or definition.get("depends_on",[])!=([parent] if child else []):
            raise ValueError("assembly parent changed")
    return children


def read_stage(run):
    return json.loads((run/"AuthoringRun.json").read_bytes())


def Install(ledger, policy_path, policy_sha256, allowance_directory, jobs):
    path = Path(policy_path).resolve(strict=True)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != policy_sha256:
        raise ValueError('allowance policy changed')
    policy = json.loads(raw)
    if policy.get('schema') != 1 or type(policy.get('case_budget')) is not int or policy['case_budget'] < 0:
        raise ValueError('invalid fixed allowance policy')
    root = Path(allowance_directory).resolve(strict=True)
    if root != Path(policy['allowance_directory']).resolve(strict=True):
        raise ValueError('wrong allowance directory')
    marker = root/'PolicyPin.json'
    if marker.is_symlink() or json.loads(marker.read_bytes()) != dict(policy_sha256=policy_sha256):
        raise ValueError('wrong allowance marker')
    source = Path(policy['source_root']).resolve(strict=True)
    if (subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip() != policy['source_revision']
            or subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=all'])):
        raise ValueError('allowance source checkout changed')
    run = Path(policy['run']).resolve(strict=True)
    if run/'Store' != ledger.objects.root:
        raise ValueError('allowance is for another controller')
    required = {'AuthoringPlan.json','AuthoringSubmissions.json','AuthoringRun.json','Supervisor.json','Registry.json','SolidWorksHost.json'}
    if not required.issubset(policy['hashes']):
        raise ValueError('incomplete original owner artifact pins')
    for name,pin in policy['hashes'].items():
        if sha256((run/name).read_bytes()).hexdigest() != pin:
            raise ValueError('original owner artifact changed')
    plan = json.loads((run/'AuthoringPlan.json').read_bytes())
    submissions = json.loads((run/'AuthoringSubmissions.json').read_bytes())['submissions']
    roster = {}
    for item in submissions:
        for job in item['capture']:
            roster.setdefault(job,[]).extend(item['samples'])
    if ({job:sorted(ids) for job,ids in roster.items()} != policy['jobs']
            or sum(map(len,roster.values())) != len(plan['samples'])
            or set(sum(roster.values(),[])) != set(plan['samples'])
            or policy['case_budget'] > len(plan['samples'])):
        raise ValueError('allowance roster differs from original plan')
    host = Path(policy['host']['path']).resolve(strict=True)
    if sha256(host.read_bytes()).hexdigest() != policy['host']['sha256']:
        raise ValueError('original owner host changed')
    if not isinstance(jobs,list) or not jobs or len(jobs)!=len(set(jobs)) or not set(jobs)<=set(policy['jobs']):
        raise ValueError('invalid precharged job roster')
    definitions = [json.loads(row[0]) for row in ledger.db.execute('SELECT definition FROM jobs')]
    if sha256(json.dumps(definitions,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=policy['job_definitions_sha256']:
        raise ValueError('original job definitions changed')
    allowance = root/'Allowance.sqlite3'
    if allowance.is_symlink() or allowance.resolve(strict=True) != allowance:
        raise ValueError('allowance ledger redirected')
    with sqlite3.connect(allowance.as_uri()+'?mode=ro',uri=True) as db:
        charges = {r[0]:(r[1],r[2]) for r in db.execute('SELECT job,cases,state FROM charges')}
    if any(type(n) is not int or n <= 0 or state not in ('started','sealed') for n,state in charges.values()) or sum(n for n,_ in charges.values()) > policy['case_budget']:
        raise ValueError('invalid or exhausted allowance accounting')
    dependent=set()
    if read_stage(run).get("assembly_stage") is True:
        if set(jobs)!=set(roster) or policy["case_budget"]!=4:
            raise ValueError("assembly requires full fixed precharge")
        dependent=AssemblyRoster(ledger.db,run,policy)
    for job in jobs:
        row = ledger.db.execute('SELECT kind,state,attempts FROM jobs WHERE id=?',(job,)).fetchone()
        if (row is None or row['kind']!='capture.catalogue.solidworks.batch' or row['attempts'] != 0
                or (job not in dependent and row['state'] not in ('waiting_application','queued'))
                or ledger.db.execute('SELECT 1 FROM attempts WHERE job_id=? LIMIT 1',(job,)).fetchone()
                or charges.get(job)!=(len(policy['jobs'][job]),'started')):
            raise ValueError('job is not an unattempted precharged capture')
    if Installed(ledger):
        raise ValueError('held capture fence already installed')
    ledger.db.execute('CREATE TABLE held_capture_jobs (job_id TEXT PRIMARY KEY, policy_sha256 TEXT NOT NULL)')
    ledger.db.execute('CREATE TABLE held_capture_meta (policy_path TEXT NOT NULL, policy_sha256 TEXT NOT NULL, allowance TEXT NOT NULL)')
    ledger.db.execute('INSERT INTO held_capture_meta VALUES (?,?,?)',(str(path),policy_sha256,str(root)))
    ledger.db.executemany('INSERT INTO held_capture_jobs VALUES (?,?)',[(j,policy_sha256) for j in sorted(jobs)])
    ledger.db.execute("INSERT INTO settings VALUES ('held_capture_fence',1)")
    ledger.event(None,'held_capture_fence_installed',dict(policy_sha256=policy_sha256,jobs=sorted(jobs)))
    return dict(status='installed',jobs=sorted(jobs),policy_sha256=policy_sha256,capture_authorized=False)


def CheckBacking(ledger):
    if not Installed(ledger):
        return
    records = ledger.db.execute('SELECT policy_path,policy_sha256,allowance FROM held_capture_meta').fetchall()
    if len(records) != 1:
        raise ValueError('held capture fence binding changed')
    path, pin, root = records[0]
    path, root = Path(path), Path(root)
    if path.resolve(strict=True) != path or root.resolve(strict=True) != root:
        raise ValueError('held capture backing redirected')
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError('held capture policy changed')
    policy = json.loads(raw)
    if Path(policy['allowance_directory']).resolve(strict=True) != root:
        raise ValueError('held capture allowance changed')
    marker, database = root/'PolicyPin.json', root/'Allowance.sqlite3'
    if (marker.is_symlink() or database.is_symlink() or database.resolve(strict=True) != database
            or json.loads(marker.read_bytes()) != dict(policy_sha256=pin)):
        raise ValueError('held capture allowance marker changed')
    with sqlite3.connect(database.resolve(strict=True).as_uri()+'?mode=ro',uri=True) as db:
        charges = {r[0]:(r[1],r[2]) for r in db.execute('SELECT job,cases,state FROM charges')}
    for row in ledger.db.execute('SELECT job_id,policy_sha256 FROM held_capture_jobs'):
        job, bound = row
        if bound != pin or job not in policy['jobs'] or charges.get(job) not in (
                (len(policy['jobs'][job]),'started'),(len(policy['jobs'][job]),'sealed')):
            raise ValueError('held capture precharge lost')


def Verify(ledger, row):
    if Installed(ledger) and row['kind']=='capture.catalogue.solidworks.batch':
        CheckBacking(ledger)
        if (not ledger.db.execute('SELECT 1 FROM held_capture_jobs WHERE job_id=?',(row['id'],)).fetchone()
                or ledger.db.execute('SELECT 1 FROM attempts WHERE job_id=? LIMIT 1',(row['id'],)).fetchone()):
            raise ValueError('capture is outside the unattempted precharged fence')
