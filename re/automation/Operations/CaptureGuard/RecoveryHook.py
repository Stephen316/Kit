import pathlib
import subprocess
import sys

from CustodyFiles import publish, read
from CustodyClient import CustodyClient


class RecoveryHook:
    def __init__(self, path, gate):
        self.path = path
        self.gate = gate
        self.started = False
        self.child = None

    def tick(self, state):
        if self.started or not self.path.exists():
            return
        try:
            config = read(self.path)
            if config.get('armed') is not True:
                return
            names = {entry['name'] for entry in state['cohorts']}
            if config['after'] not in names:
                return
            predecessor = next(entry for entry in state['cohorts'] if entry['name'] == config['after'])
            if not predecessor.get('started') and predecessor.get('counts', {}).get('capture_pending', 0):
                return
            if config['before'] in names:
                raise ValueError('recovery boundary already passed')
            stage = pathlib.Path(config['stage']).resolve(strict=True)
            started = stage / 'ServiceStarted.json'
            if started.exists():
                self.started = True
                state['recovery_service'] = 'attempt already recorded; no automatic retry'
                return
            publish(started, dict(gate=str(self.gate.folder), config=str(self.path)))
            self.started = True
            client = CustodyClient(self.gate.folder)
            request = client.request(owner=config['owner'], after=config['after'], before=config['before'],
                                     lease_seconds=config['lease_seconds'], wait_seconds=config['wait_seconds'])
            with (stage / 'Service.stdout.log').open('xb') as output, (stage / 'Service.stderr.log').open('xb') as errors:
                self.child = subprocess.Popen([sys.executable, '-B', str(pathlib.Path(__file__).with_name('RecoveryService.py')),
                        str(self.path), str(self.gate.folder), str(request)], stdin=subprocess.DEVNULL, stdout=output, stderr=errors,
                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            state['recovery_service'] = dict(pid=self.child.pid, stage=str(stage))
        except Exception as error:
            if 'request' in locals():
                client.finish(request)
            self.started = True
            state['recovery_service_error'] = str(error)
