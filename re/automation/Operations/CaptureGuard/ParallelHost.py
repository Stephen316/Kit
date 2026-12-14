import datetime
import hashlib
import json
import pathlib


def ReadHost(record):
    path = pathlib.Path(record['path'])
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != record['sha256']:
        raise ValueError('generated cohort host hash changed')
    host = json.loads(data)
    if host.get('verification_mode') != 'fresh_process':
        raise ValueError('generated cohort host must retain fresh_process')
    return path, host


def FailureEvidence(run):
    root = pathlib.Path(run) / 'Catalogue' / 'NativeAttempts'
    if not root.exists():
        return None
    for schedule in sorted(root.glob('*/Capture/DesktopSchedule.json')):
        if schedule.is_symlink() or not schedule.resolve().is_relative_to(root.resolve()):
            raise ValueError('capture evidence escapes cohort')
        report = json.loads(schedule.read_bytes())
        if report.get('status') not in ('failed', 'partial', 'rejected'):
            continue
        for lifetime in sorted(schedule.parent.glob('*/Lifetime.json')):
            if lifetime.is_symlink() or not lifetime.resolve().is_relative_to(root.resolve()):
                raise ValueError('phase evidence escapes cohort')
            raw = lifetime.read_bytes()
            life = json.loads(raw)
            if not life.get('failure') or life.get('attached') is not None:
                continue
            reason = None
            worker_evidence = {}
            if life.get('unexpected_native_exit'):
                reason = 'native exit before attachment'
            elif life.get('retry_kind') == 'owned_registration_timeout':
                reason = 'owned registration timeout'
            else:
                log = lifetime.parent / 'Worker.log'
                if log.exists():
                    if log.is_symlink() or not log.resolve().is_relative_to(root.resolve()):
                        raise ValueError('worker evidence escapes cohort')
                    text = log.read_text(errors='replace')
                    if 'Owned SOLIDWORKS automation unavailable' in text or 'attachment identity differs' in text:
                        reason = 'owned attachment failure'
                        worker_evidence = {'worker_log': str(log),
                                           'worker_log_sha256': hashlib.sha256(log.read_bytes()).hexdigest()}
            if reason:
                return {**worker_evidence, 'reason': reason, 'schedule': str(schedule),
                        'schedule_sha256': hashlib.sha256(schedule.read_bytes()).hexdigest(),
                        'lifetime': str(lifetime), 'lifetime_sha256': hashlib.sha256(raw).hexdigest()}
    return None


class ParallelHost:
    def __init__(self, policy, directory):
        self.policy = policy
        self.receipt = pathlib.Path(directory) / 'ParallelHostFallback.json'
        self.fallback = json.loads(self.receipt.read_bytes()) if self.receipt.exists() else None
        _, serial = ReadHost(policy['serial'])
        _, parallel = ReadHost(policy['parallel'])
        if serial.get('desktop_workers') != 1 or parallel.get('desktop_workers') != 5:
            raise ValueError('host policy requires one and five workers')
        expected = dict(serial, desktop_workers=5)
        if parallel != expected or serial.get('desktop_group_size') != 1:
            raise ValueError('parallel host may change only desktop_workers')
        if serial.get('desktop_schedule') != 'staggered' or serial.get('desktop_oracle_wait_seconds') != 1800:
            raise ValueError('host policy must preserve staggered bounded oracle admission')

    def observe(self, entries):
        if self.fallback is not None:
            return
        for entry in entries:
            selected = entry.get('generated_host')
            if selected != self.policy['parallel']:
                continue
            evidence = FailureEvidence(entry['run'])
            if evidence is not None:
                receipt = {'schema_version': 1, 'cohort': entry['name'],
                           'at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                           'parallel': selected, 'selected': self.policy['serial'], 'evidence': evidence}
                with self.receipt.open('x') as output:
                    json.dump(receipt, output, indent=2)
                    output.flush()
                    import os
                    os.fsync(output.fileno())
                self.fallback = receipt
                return

    def select(self):
        record = self.policy['serial' if self.fallback is not None else 'parallel']
        path, _ = ReadHost(record)
        return path, dict(record)
