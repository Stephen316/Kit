import hashlib
import json
import pathlib

from HostRecovery import ObserveHost, RepairHost
from HostReclassify import ReclassifyHost

from MemoryAdmission import ProjectMemory
from HostJournal import Archive


def ReadHost(record):
    path = pathlib.Path(record['path'])
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != record['sha256']:
        raise ValueError('generated cohort host hash changed')
    host = json.loads(data)
    if host.get('verification_mode') != 'fresh_process':
        raise ValueError('generated cohort host must retain fresh_process')
    return path, host


def PrepareCommand(root, run, mode, case_file, selected_host):
    import sys
    return [sys.executable,'-B',str(root/'re/automation/InferenceGrid/RunFeatureCatalogue.py'),'--directory',str(run),
            '--batch-format','solidworks','--catalogue',str(root/'re/solidworks/PlannerCatalog/Sources/FeaturePlan.json'),
            '--author-samples','--capture-mode',mode,'--authoring-grid','baseline','--authoring-cases',str(case_file),
            '--solidworks-host',str(selected_host),'--workers','2','--reserved-memory-mib','5120','--max-seconds','1']


def ResumeCommand(root, run, seconds=86400):
    import sys
    return [sys.executable,'-B',str(root/'re/automation/InferenceGrid/RunFeatureCatalogue.py'),'--directory',str(run),
            '--batch-format','solidworks','--resume','--native-ready','--max-seconds',str(seconds)]


def RoutineHost(directory, selected):
    _, host = ReadHost(selected)
    routine = {key: value for key, value in host.items() if key not in {'desktop_workers', 'desktop_schedule', 'desktop_group_size',
                                                               'desktop_oracle_wait_seconds', 'desktop_learned_commit_margin', 'desktop_standby'}}
    routine['verification_mode'] = 'document_reopen'
    routine['routine_owner'] = 'batch'
    raw = json.dumps(routine, sort_keys=True, indent=2, allow_nan=False).encode()
    path = Archive(pathlib.Path(directory) / 'RoutineHosts', raw)
    return path, {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest()}


class ParallelHost:
    def __init__(self, policy, directory, *, wer_roots=None, event_files=None):
        self.policy = policy
        self.wer_roots = wer_roots
        self.event_files = event_files
        self.receipt = pathlib.Path(directory) / 'ParallelHostFallback.json'
        self.fallback = json.loads(self.receipt.read_bytes()) if self.receipt.exists() else None
        if self.fallback is not None and self.fallback.get('kind') == 'measured_recovery':
            raw = self.receipt.read_bytes()
            archive = self.receipt.parent / 'ParallelHostTransitions'
            transition = archive / (hashlib.sha256(raw).hexdigest() + '.json')
            predecessor = archive / (self.fallback['previous_sha256'] + '.json')
            if archive.is_symlink() or archive.is_junction() or transition.is_symlink() or predecessor.is_symlink():
                raise ValueError('recovery history custody changed')
            prior = predecessor.read_bytes()
            if transition.read_bytes() != raw or hashlib.sha256(prior).hexdigest() != self.fallback['previous_sha256'] or json.loads(prior) != self.fallback['history'][0]:
                raise ValueError('append-only recovery history changed')
        _, serial = ReadHost(policy['serial'])
        _, reduced = ReadHost(policy['reduced'])
        _, parallel = ReadHost(policy['parallel'])
        if serial.get('desktop_workers') != 1 or reduced != dict(serial, desktop_workers=3) or parallel != dict(serial, desktop_workers=5):
            raise ValueError('host policy requires otherwise identical one three and five worker hosts')
        if serial.get('desktop_group_size') != 1 or serial.get('desktop_schedule') != 'staggered' or serial.get('desktop_oracle_wait_seconds') != 1800:
            raise ValueError('host policy must preserve group size and staggered bounded oracle admission')
        self.rungs = ['parallel', 'reduced', 'serial']
        if 'expanded' in policy:
            _, expanded = ReadHost(policy['expanded'])
            if expanded != dict(serial, desktop_workers=7):
                raise ValueError('seven worker host must otherwise match the existing host ladder')
            self.rungs.insert(0, 'expanded')
        if set(policy) != set(self.rungs):
            raise ValueError('unexpected host policy records')
        self.last_admission = None
        if self.fallback is not None and self.fallback['selected'] not in policy.values():
            raise ValueError('fallback receipt belongs to a different host policy')

    def observe(self, entries, *, free_memory_bytes=None, budget=None):
        return ObserveHost(self, entries, free_memory_bytes=free_memory_bytes, budget=budget)

    def repair(self, record):
        return RepairHost(self, record)

    def reclassify(self, record, *, free_memory_bytes=None, budget=None):
        return ReclassifyHost(self, record, free_memory_bytes=free_memory_bytes, budget=budget)

    def select(self, *, free_memory_bytes=None, budget=None):
        record = self.policy[self.rungs[0]] if self.fallback is None else self.fallback['selected']
        if 'expanded' in self.policy:
            if budget is None or free_memory_bytes is None:
                raise ValueError('seven worker policy requires measured live memory admission')
            start = next(index for index, name in enumerate(self.rungs) if self.policy[name] == record)
            candidates = []
            for name in self.rungs[start:]:
                if name == 'serial' and record != self.policy['serial']:
                    continue
                _, host = ReadHost(self.policy[name])
                decision = ProjectMemory(free_memory_bytes, host['desktop_workers'], budget)
                candidates.append(dict(decision, host=self.policy[name]))
                if decision['admitted']:
                    self.last_admission = dict(decision, selected=self.policy[name], candidates=candidates,
                                               failure_ceiling=record, reason='highest affordable rung within recorded startup failure ceiling')
                    return ReadHost(self.policy[name])[0], dict(self.policy[name])
            self.last_admission = dict(selected=None, candidates=candidates, failure_ceiling=record,
                                       reason='no permitted rung preserves the six GiB reserve')
            return None, None
        path, _ = ReadHost(record)
        return path, dict(record)
