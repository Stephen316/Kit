import hashlib
import json
import pathlib
import subprocess
import sys
import sqlite3

from CaptureAdmission import Publish, Reports, Snapshot, Token
from CustodyFiles import ProcessCreation
from VariantAcceptance import VariantAcceptance


class AutoGate:
    def __init__(self, directory, deployment, host_policy=None):
        self.directory = pathlib.Path(directory)
        self.path = self.directory / 'VariantAcceptance.json'
        self.acceptance = VariantAcceptance(json.loads(self.path.read_bytes()) if self.path.exists() else None)
        self.canaries = deployment.get('native_canaries', [])
        self.host_policy = host_policy
        self.events = self.acceptance.record.setdefault('events', [])
        self.canary_states = self.acceptance.record.setdefault('canary_states', {})
        self.recover_interrupted()

    def recover_interrupted(self):
        changed=False
        for identity,state in sorted(self.canary_states.items()):
            if state.get('status')!='running':
                continue
            worker=state.get('worker')
            if worker is not None and worker.get('created') is not None and ProcessCreation(worker['pid'])==worker['created']:
                continue
            receipt=dict(kind='canary_interrupted',id=identity,source=state.get('source'),output=state.get('output'),worker=worker,
                variants=state.get('variants',[]),reason='canary worker is not alive with its recorded creation time; its variants stay held')
            raw=json.dumps(receipt,sort_keys=True,indent=2).encode()
            directory=self.directory/'CanaryInterruptions';directory.mkdir(exist_ok=True)
            path=directory/(identity+'-'+hashlib.sha256(raw).hexdigest()+'.json')
            if not path.exists():
                with path.open('xb') as output:output.write(raw)
            self.canary_states[identity]=dict(state,status='interrupted',accepted=False,receipt=str(path),receipt_sha256=hashlib.sha256(raw).hexdigest())
            self.events.append(dict(kind='canary_interrupted',id=identity,receipt=str(path)))
            changed=True
        if changed:
            self.save()

    def save(self):
        temporary = self.path.with_suffix('.next.json')
        temporary.write_text(json.dumps(self.acceptance.record, indent=2))
        temporary.replace(self.path)

    def eligible(self, variant, source):
        if variant == 'P05':
            return False
        if variant == 'revolve-cut':
            return any(row['accepted'] and row['source'] == source and variant in row['variants'] for row in self.acceptance.record['canaries'])
        return self.acceptance.eligible(variant, source)

    def managed(self, entry):
        return entry.get('capture_gate') is True and not entry.get('historical')

    def observe(self, entries):
        for entry in entries:
            if entry.get('historical') and not entry.get('acceptance_evidence'):
                continue
            snapshot = Snapshot(entry['run'])
            for report in Reports(entry['run'], snapshot):
                self.acceptance.observe(report)
        self.save()

    def dominated(self, entry, snapshot):
        plan = json.loads((pathlib.Path(entry['run']) / 'AuthoringPlan.json').read_bytes())
        submissions = json.loads((pathlib.Path(entry['run']) / 'AuthoringSubmissions.json').read_bytes())['submissions']
        pending = set(snapshot['pending'])
        samples = {sample for row in submissions if pending.intersection(row['capture']) for sample in row['samples']}
        variants = [plan['samples'][sample]['case']['recipe'] for sample in samples]
        rejected = sum(not self.eligible(variant, entry['source_pin']) for variant in variants)
        return bool(variants) and rejected * 2 > len(variants)

    def held_jobs(self, entry, snapshot):
        run=pathlib.Path(entry['run'])
        plan=json.loads((run/'AuthoringPlan.json').read_bytes())
        submissions=json.loads((run/'AuthoringSubmissions.json').read_bytes())['submissions']
        variants={}
        for row in submissions:
            for identity in row['capture']:
                variants.setdefault(identity,set()).update(plan['samples'][sample]['case']['recipe'] for sample in row['samples'])
        connection=sqlite3.connect((run/'Store/ledger.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=3)
        try:
            definitions=dict(connection.execute("SELECT id,definition FROM jobs WHERE kind='capture.catalogue.solidworks.batch'"))
        finally:
            connection.close()
        held={}
        for identity in snapshot['pending']:
            recipes=variants.get(identity)
            if not recipes:
                raise ValueError('pending capture batch lacks a complete sealed variant roster')
            rejected=sorted(recipe for recipe in recipes if not self.eligible(recipe,entry['source_pin']))
            if rejected:
                held[identity]=dict(definition_hash=hashlib.sha256(definitions[identity].encode()).hexdigest(),
                    variants=rejected,source=entry['source_pin'],reason='batch contains a source bound ineligible variant')
        if held:
            receipt=dict(kind='variant_batch_holds',source=entry['source_pin'],token=Token(snapshot),held_jobs=held)
            raw=json.dumps(receipt,sort_keys=True,indent=2).encode()
            directory=run/'CaptureVariantHolds';directory.mkdir(exist_ok=True)
            path=directory/(hashlib.sha256(raw).hexdigest()+'.json')
            if path.exists():
                if path.read_bytes()!=raw:raise ValueError('held variant receipt changed')
            else:
                with path.open('xb') as output:output.write(raw)
        return held

    def held_variants(self, source=None):
        return [dict(variant=variant,**proof) for variant,proof in sorted(self.acceptance.record['exclusions'].items())
            if source is None or not self.eligible(variant,source)]

    def boundary(self, entries, native_running, admission_ready=True, *, free_memory_bytes=None, budget=None):
        self.recover_interrupted()
        managed = [entry for entry in entries if self.managed(entry)]
        snapshots = {entry['name']: Snapshot(entry['run']) for entry in managed}
        for entry in managed:
            for report in Reports(entry['run'], snapshots[entry['name']]):
                self.acceptance.observe(report)
        self.save()
        due = [row for row in self.canaries if row['id'] not in self.canary_states]
        canary_ready=admission_ready
        if due and self.host_policy is not None:
            path,selected=self.host_policy.select(free_memory_bytes=free_memory_bytes,budget=budget)
            canary_ready=canary_ready and path is not None and json.loads(path.read_bytes()).get('desktop_workers',1)>=3
            if not canary_ready and (not self.events or self.events[-1].get('kind')!='canary_deferred_for_memory_or_serial_probation'):
                self.events.append(dict(kind='canary_deferred_for_memory_or_serial_probation',id=due[0]['id'],decision=self.host_policy.last_admission))
                self.save()
        runnable_due=due if canary_ready else []
        holds={entry['name']:self.held_jobs(entry,snapshots[entry['name']]) for entry in managed}
        switching = [entry for entry in managed if not entry.get('superseded') and snapshots[entry['name']]['pending']
            and len(holds[entry['name']])==len(snapshots[entry['name']]['pending'])]
        held = bool(runnable_due or switching or any(value.get('status') == 'running' for value in self.canary_states.values()))
        for entry in managed:
            status = 'superseded' if entry.get('superseded') else 'verification' if held else 'capture'
            Publish(entry['run'], status, snapshots[entry['name']], 'native verification or variant acceptance boundary',holds[entry['name']])
        if native_running or any(row['open_attempts'] for row in snapshots.values()):
            return False
        if switching:
            for entry in switching:
                entry.update(superseded=True, settled=True, superseded_reason='all remaining queued batches contain held variants; passing work may refill separately', historical_resume='sealed source/config/ledger retained; source bound fix canary required')
                Publish(entry['run'], 'superseded', snapshots[entry['name']], entry['superseded_reason'],holds[entry['name']])
                self.events.append(dict(kind='superseded', cohort=entry['name'], source=entry['source_pin']))
            self.save()
            return True
        if runnable_due:
            try:
                self.run_canary(runnable_due[0],free_memory_bytes=free_memory_bytes,budget=budget)
            except (OSError,ValueError) as error:
                configuration=runnable_due[0]
                self.canary_states[configuration['id']]=dict(status='refused',accepted=False,source=configuration['source_pin'],reason=str(error))
                self.save()
        return False

    def run_canary(self, configuration, *, free_memory_bytes=None, budget=None):
        configuration = dict(configuration)
        if self.host_policy is not None:
            path, selected = self.host_policy.select(free_memory_bytes=free_memory_bytes,budget=budget)
            if path is None:
                self.events.append(dict(kind='canary_memory_refusal',id=configuration['id'],decision=self.host_policy.last_admission))
                self.save()
                return
            configuration.update(host=str(path), host_sha256=selected['sha256'])
        identity = configuration['id']
        if not configuration['fix_pins'] or any(subprocess.run(['git', '-C', configuration['source_root'], 'merge-base', '--is-ancestor', fix, configuration['source_pin']], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode for fix in configuration['fix_pins']):
            raise ValueError('canary source does not contain every declared fix pin')
        output = pathlib.Path(configuration['output'])
        output.mkdir()
        config_path = output / 'Canary.json'
        config_path.write_text(json.dumps(configuration, indent=2))
        self.canary_states[identity] = dict(status='running', source=configuration['source_pin'], output=str(output), variants=configuration['variants'])
        self.save()
        with (output / 'stdout.log').open('xb') as stdout, (output / 'stderr.log').open('xb') as stderr:
            result = subprocess.Popen([sys.executable, '-B', str(pathlib.Path(__file__).with_name('CanaryWorker.py')), str(config_path)], stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
            self.canary_states[identity]['worker'] = dict(pid=result.pid, created=ProcessCreation(result.pid))
            self.save()
            result.wait()
        report_path = output / 'Reports.json'
        reports = json.loads(report_path.read_bytes()) if report_path.exists() else []
        evidence = dict(exit_code=result.returncode, report_sha256=hashlib.sha256(report_path.read_bytes()).hexdigest() if report_path.exists() else None)
        receipt = self.acceptance.canary(configuration['source_pin'], configuration['variants'], reports if result.returncode == 0 else [], evidence)
        self.canary_states[identity] = dict(status='completed', **receipt)
        self.save()
