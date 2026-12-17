import math
import os
import time
import uuid
import hashlib
import json

from CustodyBoundary import BoundaryMutex, open_attempts
from CustodyFiles import CimFiletime, publish, read, safe_path


class CustodyGuard:
    def __init__(self, folder, home, processes, *, oracle='Local\\KitResearchControllerOracle', launcher=None, commit_root=None, max_overrun_seconds=3600):
        if launcher is None:
            from CustodyBoundary import launcher
        if launcher is None or not launcher.held:
            raise RuntimeError('custody guard must run inside its owning launcher')
        self.launcher = launcher
        self.commit_root = safe_path(commit_root) if commit_root is not None else None
        self.folder = safe_path(folder)
        self.folder.mkdir(parents=True, exist_ok=False)
        self.home = safe_path(home)
        self.processes = processes
        self.mutex = BoundaryMutex(oracle)
        self.identity = dict(pid=os.getpid(), nonce=uuid.uuid4().hex)
        self.active = None
        self.done = set()
        self.deadline = 0
        self.phase = None
        self.cycle = 0
        self.max_overrun = max_overrun_seconds
        self.overrun_started = None
        publish(self.folder / 'Identity.json', self.identity)

    def event(self, name, **details):
        publish(self.active / (name + '.json'), dict(identity=self.identity, token=self.active.name,
                at=time.time(), **details))

    def end(self, name, **details):
        try:
            self.event(name, **details)
        finally:
            self.mutex.release()
            self.done.add(self.active.name)
            self.active = None
            self.phase = None
            self.overrun_started = None

    def select(self, state):
        for path in sorted(self.folder.glob('*/Request.json')):
            token = path.parent.name
            if token in self.done:
                continue
            self.active = safe_path(path.parent)
            try:
                if uuid.UUID(hex=token).hex != token:
                    raise ValueError('invalid custody token')
                request = read(path)
                if request['identity'] != self.identity or request['token'] != token:
                    raise ValueError('request names another guard incarnation')
                for key in ('lease_seconds', 'wait_seconds'):
                    value = request[key]
                    if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 3600:
                        raise ValueError('custody durations must be positive and at most one hour')
                if not isinstance(request['owner'], str) or not 1 <= len(request['owner']) <= 200:
                    raise ValueError('custody owner missing')
                age = time.time() - request['at']
                if not 0 <= age < request['wait_seconds']:
                    raise ValueError('custody request is stale')
                names = {entry['name'] for entry in state['cohorts']}
                if request['after'] not in names or request['before'] in names:
                    raise ValueError('requested cohort boundary is unavailable')
                self.request = request
                self.cycle = 0
                self.phase = 'draining'
                self.deadline = time.monotonic() + request['wait_seconds'] - age
                self.event('Draining')
                return
            except (ValueError, KeyError, TypeError) as error:
                self.end('Rejected', reason=str(error))

    def tick(self, state, supervisors):
        if not self.launcher.held:
            raise RuntimeError('launcher custody was lost')
        state['custody_directory'] = str(self.folder)
        if self.active is None:
            self.select(state)
        if self.active is None:
            return False
        if (self.active / 'Finish.json').exists():
            message = read(self.active / 'Finish.json')
            if message == dict(identity=self.identity, token=self.active.name):
                self.end('Released')
                return False
        if time.monotonic() >= self.deadline:
            if self.phase == 'working' and self.child_alive():
                state['admission_wait'] = 'cooperative custody working past its lease while its owned recovery child is alive'
                if self.overrun_started is None:
                    self.overrun_started = time.monotonic()
                    self.event('Overrun' + str(self.cycle), reason='lease deadline reached while the owned recovery child is alive')
                incident = self.active / ('OverrunIncident' + str(self.cycle) + '.json')
                if time.monotonic() - self.overrun_started >= self.max_overrun and not incident.exists():
                    self.event('OverrunIncident' + str(self.cycle), reason='maximum overrun reached; admission stays closed only while the owned recovery child is alive',
                               max_overrun_seconds=self.max_overrun)
                if incident.exists():
                    state['custody_incident'] = str(incident)
                return True
            self.end('Expired', phase=self.phase)
            return False
        state['admission_wait'] = 'cooperative custody ' + self.phase
        state['custody_token'] = self.active.name
        if self.phase == 'draining':
            if supervisors or any('RunFeatureCatalogue.py' in command for _, _, command, _ in self.processes()):
                return True
            if any(entry.get('counts', {}).get('capture_pending', 0) for entry in state['cohorts'] if not entry.get('historical')):
                return True
            if not self.mutex.acquire():
                return True
            try:
                attempts = open_attempts(self.home, state['cohorts'])
                native = [pid for pid, name, _, _ in self.processes() if name.lower() == 'sldworks.exe']
                if attempts or native:
                    self.mutex.release()
                    return True
                if time.monotonic() >= self.deadline:
                    self.end('Expired', phase='draining')
                    return False
                self.phase = 'held'
                self.deadline = time.monotonic() + self.request['lease_seconds']
                self.expires = time.time() + self.request['lease_seconds']
                self.event('Held', owner=self.request['owner'], open_attempts=0, native_processes=[],
                           mutex='Local\\KitResearchControllerOracle', mutex_held=True,
                           launcher_held=True, expires=self.expires)
            except Exception as error:
                self.mutex.release()
                state['custody_wait'] = str(error)
        elif self.phase == 'held' and (self.active / ('Begin' + str(self.cycle) + '.json')).exists():
            if read(self.active / ('Begin' + str(self.cycle) + '.json')) == dict(identity=self.identity, token=self.active.name):
                self.mutex.release()
                self.phase = 'working'
                self.event('Working' + str(self.cycle), expires=self.expires)
        elif self.phase == 'working' and (self.active / ('Rehold' + str(self.cycle) + '.json')).exists():
            if read(self.active / ('Rehold' + str(self.cycle) + '.json')) == dict(identity=self.identity, token=self.active.name):
                if self.mutex.acquire():
                    if open_attempts(self.home, state['cohorts']) or any(name.lower() == 'sldworks.exe' for _, name, _, _ in self.processes()):
                        self.mutex.release()
                    else:
                        self.phase = 'held'
                        self.cycle += 1
                        self.event('Reheld' + str(self.cycle), expires=self.expires)
        if self.phase == 'held':
            for path in self.active.glob('Inspect*.json'):
                reply = path.with_name('Observed' + path.stem[7:] + '.json')
                if not reply.exists() and read(path) == dict(identity=self.identity, token=self.active.name):
                    attempts = open_attempts(self.home, state['cohorts'])
                    native = [pid for pid, name, _, _ in self.processes() if name.lower() == 'sldworks.exe']
                    if attempts == 0 and not native and time.monotonic() < self.deadline:
                        publish(reply, dict(owner=self.request['owner'], mutex='Local\\KitResearchControllerOracle',
                                mutex_held=self.mutex.held, launcher_held=True, open_attempts=attempts,
                                native_processes=native, at=time.time()))
            path = self.active / ('Commit' + str(self.cycle) + '.json')
            result = self.active / ('Committed' + str(self.cycle) + '.json')
            if path.exists() and not result.exists():
                self.commit(read(path), state)
                publish(result, dict(committed=True, at=time.time()))
        return True

    def child_alive(self):
        path = self.active / ('Child' + str(self.cycle) + '.json')
        if not path.exists():
            return False
        child = read(path)
        if child.get('identity') != self.identity or child.get('token') != self.active.name or type(child.get('created')) is not int:
            return False
        for pid, _, command, created in self.processes():
            filetime = CimFiletime(created)
            if pid == child['pid'] and command == child['command'] and filetime is not None and abs(filetime - child['created']) < 10000:
                return True
        return False

    def commit(self, message, state):
        if self.commit_root is None or message['identity'] != self.identity or message['token'] != self.active.name:
            raise ValueError('recovery publication lacks launcher authority')
        current = safe_path(self.commit_root / 'ParallelHostFallback.json')
        pending = safe_path(self.commit_root / 'ParallelHostFallback.recovery.next.json')
        raw = pending.read_bytes()
        transition = json.loads(raw)
        previous = current.read_bytes()
        pin = hashlib.sha256(raw).hexdigest()
        prior_pin = hashlib.sha256(previous).hexdigest()
        if message['sha256'] != pin or message['previous_sha256'] != prior_pin:
            raise ValueError('recovery publication pins changed')
        archive = safe_path(self.commit_root / 'ParallelHostTransitions')
        if (safe_path(archive / (pin + '.json')).read_bytes() != raw
            or safe_path(archive / (prior_pin + '.json')).read_bytes() != previous
            or transition['kind'] != 'measured_recovery' or transition['previous_sha256'] != prior_pin
            or transition['history'] != [json.loads(previous)]):
            raise ValueError('recovery immutable journal changed')
        if open_attempts(self.home, state['cohorts']) or any(name.lower() == 'sldworks.exe' for _, name, _, _ in self.processes()):
            raise ValueError('recovery publication boundary changed')
        if not self.mutex.held or time.monotonic() >= self.deadline:
            raise ValueError('recovery publication lease expired')
        pending.replace(current)

    def close(self):
        try:
            if self.active is not None:
                self.end('GuardExited')
        finally:
            self.mutex.close()

    def safe_tick(self, state, supervisors):
        try:
            return self.tick(state, supervisors)
        except Exception as error:
            state['custody_error'] = str(error)
            if self.active is not None:
                try:
                    self.end('ProtocolError', reason=str(error))
                except Exception as publication:
                    state['custody_error'] += '; event publication failed: ' + str(publication)
            self.mutex.release()
            return False

    def can_admit(self):
        if self.active is not None:
            return False
        if not self.mutex.acquire():
            return False
        self.mutex.release()
        return True
