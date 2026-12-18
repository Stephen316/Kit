# SPDX-License-Identifier: MIT
"""Durable whole-batch allowance for an owner-held catalogue cohort."""
import json
import os
import sqlite3
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from CaseEvidence import CaseEvidence
from EvidenceRefill import Plan
from ProgressCapture import Read, Worktree
from ReplayRetained import Result


def CreatePolicy(status_path, status_sha256, cohort_name, case_budget, destination, allowance_directory):
    if type(case_budget) is not int or case_budget < 0:
        raise ValueError('explicit nonnegative case budget required')
    status_path = Path(status_path).resolve(strict=True)
    state = Read(status_path, status_sha256)
    found = [e for e in state['cohorts'] if e['name'] == cohort_name]
    if len(found) != 1:
        raise ValueError('unknown cohort')
    entry, = found
    if (not entry.get('sealed') or entry.get('started') or entry.get('settled')
            or entry.get('launches') or entry.get('adopt_process')
            or not state.get('retained_feature_holds', {}).get(cohort_name)):
        raise ValueError('original cohort is not an inactive held owner reservation')
    run = Path(entry['run']).resolve(strict=True)
    Worktree(entry['source_root'], entry['source_pin'])
    plan = Plan(entry)
    for name,pin in entry['hashes'].items():
        if sha256((run/name).read_bytes()).hexdigest() != pin:
            raise ValueError('original cohort artifact changed')
    Read(Path(entry['capture_host']['path']).resolve(strict=True), entry['capture_host']['sha256'])
    groups = defaultdict(list)
    for item in json.loads((run/'AuthoringSubmissions.json').read_bytes())['submissions']:
        for job in item['capture']:
            groups[job].extend(item['samples'])
    if (any(not ids or len(ids) != len(set(ids)) for ids in groups.values())
            or set(sum(groups.values(), [])) != set(plan['samples'])
            or sum(map(len,groups.values())) != len(plan['samples'])):
        raise ValueError('capture roster incomplete or duplicated')
    ledger = run/'Store/ledger.sqlite3'
    with sqlite3.connect(ledger.as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute('SELECT * FROM jobs').fetchall()
        definitions = [json.loads(row['definition']) for row in rows]
        if sha256(json.dumps(definitions,sort_keys=True,separators=(',',':')).encode()).hexdigest() != entry['job_definitions_sha256']:
            raise ValueError('owner job definitions changed')
        ids = {row['id'] for row in rows if row['kind']=='capture.catalogue.solidworks.batch'}
        if ids != set(groups) or db.execute('SELECT 1 FROM attempts LIMIT 1').fetchone():
            raise ValueError('original jobs differ or already have attempts')
    if case_budget > len(plan['samples']):
        raise ValueError('case budget exceeds original cohort')
    allowance = Path(allowance_directory).resolve(strict=True)
    if not allowance.is_dir():
        raise ValueError('allowance directory must exist')
    policy = dict(schema=1, allowance_directory=str(allowance), cohort=cohort_name, status_path=str(status_path), status_sha256=status_sha256,
                  run=str(run), source_root=entry['source_root'], source_revision=entry['source_pin'],
                  host=entry['capture_host'], hashes=entry['hashes'],
                  job_definitions_sha256=entry['job_definitions_sha256'], case_budget=case_budget,
                  jobs={job:sorted(ids) for job,ids in sorted(groups.items())})
    payload = (json.dumps(policy,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    dest = Path(destination).absolute()
    if dest.parent.resolve(strict=True) != dest.parent or dest.is_symlink():
        raise ValueError('policy destination redirected')
    fd = os.open(dest, os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_BINARY',0),0o600)
    with os.fdopen(fd,'wb') as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    return dict(path=str(dest),sha256=sha256(payload).hexdigest(),capture_authorized=False)


class HeldCohortAllowance:
    def __init__(self, policy_path, policy_sha256, directory):
        self.policy_path = Path(policy_path).resolve(strict=True)
        self.pin = policy_sha256
        self.policy = Read(self.policy_path, self.pin)
        if self.policy['schema'] != 1 or type(self.policy['case_budget']) is not int or self.policy['case_budget'] < 0:
            raise ValueError('invalid fixed allowance policy')
        root = Path(directory).absolute()
        if (root.resolve(strict=True) != root or not root.is_dir()
                or root != Path(self.policy['allowance_directory'])):
            raise ValueError('allowance directory redirected')
        marker, ledger = root/'PolicyPin.json', root/'Allowance.sqlite3'
        binding = dict(policy_sha256=self.pin)
        if not marker.exists():
            if any(root.iterdir()):
                raise ValueError('allowance initialization requires an empty directory')
            fd = os.open(marker,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            with os.fdopen(fd,'w',encoding='utf-8') as stream:
                json.dump(binding,stream,sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            db = sqlite3.connect(ledger,isolation_level=None)
            db.execute('CREATE TABLE charges (job TEXT PRIMARY KEY, cases INTEGER NOT NULL, state TEXT NOT NULL, proof TEXT)')
            db.close()
        if marker.is_symlink() or ledger.is_symlink() or not ledger.exists() or Read(marker) != binding:
            raise ValueError('allowance policy changed or ledger missing')
        self.db = sqlite3.connect(ledger,isolation_level=None,timeout=10)

    def close(self):
        self.db.close()

    def _check(self):
        if Read(self.policy_path,self.pin) != self.policy:
            raise ValueError('allowance policy changed')
        run = Path(self.policy['run']).resolve(strict=True)
        for name,pin in self.policy['hashes'].items():
            if sha256((run/name).read_bytes()).hexdigest() != pin:
                raise ValueError('owner input changed')
        Read(Path(self.policy['host']['path']).resolve(strict=True),self.policy['host']['sha256'])
        Worktree(self.policy['source_root'],self.policy['source_revision'])
        original = run/'Store/ledger.sqlite3'
        with sqlite3.connect(original.as_uri()+'?mode=ro',uri=True) as db:
            rows = db.execute('SELECT id,kind,definition FROM jobs').fetchall()
        definitions = [json.loads(row[2]) for row in rows]
        if (sha256(json.dumps(definitions,sort_keys=True,separators=(',',':')).encode()).hexdigest() != self.policy['job_definitions_sha256']
                or {r[0] for r in rows if r[1]=='capture.catalogue.solidworks.batch'} != set(self.policy['jobs'])):
            raise ValueError('original job roster changed')
        return run

    def reserve_assembly(self):
        from HeldCaptureFence import AssemblyRoster
        run=self._check()
        if self.policy["case_budget"]!=4:
            raise ValueError("assembly needs four explicitly allowed cases")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            with sqlite3.connect((run/"Store/ledger.sqlite3").as_uri()+"?mode=ro",uri=True) as db:
                AssemblyRoster(db,run,self.policy)
            expected=sorted((job,len(ids),"started") for job,ids in self.policy["jobs"].items())
            prior=sorted(self.db.execute("SELECT job,cases,state FROM charges"))
            if prior and prior!=expected:
                raise ValueError("assembly charges require owner recovery")
            if not prior:
                self.db.executemany("INSERT INTO charges VALUES (?,?,?,NULL)",expected)
            self.db.execute("COMMIT")
            return dict(jobs=sorted(self.policy["jobs"]),cases=4,capture_authorized=False)
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def start(self, job):
        run = self._check()
        if Read(run/"AuthoringRun.json").get("assembly_stage") is True:
            raise ValueError("reserve the complete assembly together")
        if job not in self.policy['jobs']:
            raise ValueError('job is outside original roster')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            prior = self.db.execute('SELECT state,proof FROM charges WHERE job=?',(job,)).fetchone()
            if prior:
                if prior[0] != 'sealed':
                    raise ValueError('interrupted or unsealed batch requires owner recovery')
                self.db.execute('COMMIT')
                return dict(status='already_sealed', proof=prior[1], capture_authorized=False)
            original = run/'Store/ledger.sqlite3'
            with sqlite3.connect(original.as_uri()+'?mode=ro',uri=True) as db:
                row = db.execute('SELECT state,attempts FROM jobs WHERE id=?',(job,)).fetchone()
                if row is None or row[0] != 'waiting_application' or row[1] != 0 or db.execute('SELECT 1 FROM attempts WHERE job_id=? LIMIT 1',(job,)).fetchone():
                    raise ValueError('original batch has prior attempts or is not waiting')
            used = self.db.execute('SELECT COALESCE(SUM(cases),0) FROM charges').fetchone()[0]
            count = len(self.policy['jobs'][job])
            if used + count > self.policy['case_budget']:
                raise ValueError('cumulative native case allowance exhausted')
            self.db.execute('INSERT INTO charges VALUES (?,?,?,NULL)',(job,count,'started'))
            self.db.execute('COMMIT')
            return dict(status='charged_inactive',cases=count,used=used+count,capture_authorized=False)
        except BaseException:
            if self.db.in_transaction:
                self.db.execute('ROLLBACK')
            raise

    def seal(self, job):
        run = self._check()
        if job not in self.policy['jobs']:
            raise ValueError('job is outside original roster')
        charge = self.db.execute('SELECT state,proof FROM charges WHERE job=?',(job,)).fetchone()
        if charge is None:
            raise ValueError('batch was not precharged')
        store = run/'Store'
        with sqlite3.connect((store/'ledger.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
            db.row_factory = sqlite3.Row
            row = db.execute('SELECT * FROM jobs WHERE id=?',(job,)).fetchone()
            attempts = db.execute('SELECT * FROM attempts WHERE job_id=?',(job,)).fetchall()
        if (row is None or row['state'] != 'completed' or len(attempts) != 1
                or attempts[0]['outcome'] != 'completed' or attempts[0]['ended'] is None):
            raise ValueError('one completed original native attempt required')
        history = dict(row)
        result = Result(store,history,'capture.catalogue.solidworks.batch')
        plan = json.loads((run/'AuthoringPlan.json').read_bytes())
        for identity in self.policy['jobs'][job]:
            CaseEvidence((run,identity,plan['samples'][identity],{'jobs':[history]}))
        proof = sha256(json.dumps(dict(receipt=history['receipt'],result=history['result'],
                                      job=job,cases=self.policy['jobs'][job]),sort_keys=True).encode()).hexdigest()
        if charge[0] == 'sealed' and charge[1] != proof:
            raise ValueError('completed receipt changed')
        if charge[0] not in ('started','sealed'):
            raise ValueError('invalid charge state')
        self.db.execute('UPDATE charges SET state=?,proof=? WHERE job=?',('sealed',proof,job))
        return dict(status='sealed',proof=proof,capture_authorized=False)
