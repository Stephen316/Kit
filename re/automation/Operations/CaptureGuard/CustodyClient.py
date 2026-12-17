import time
import uuid

from CustodyFiles import publish, read, safe_path


class CustodyClient:
    def __init__(self, folder):
        self.folder = safe_path(folder)
        self.identity = read(self.folder / 'Identity.json')

    def request(self, *, owner, after, before, lease_seconds=600, wait_seconds=3600):
        token = uuid.uuid4().hex
        path = safe_path(self.folder / token)
        path.mkdir()
        publish(path / 'Request.json', dict(identity=self.identity, token=token, owner=owner,
                after=after, before=before, lease_seconds=lease_seconds, wait_seconds=wait_seconds, at=time.time()))
        return path

    def check(self, path):
        path = safe_path(path)
        if path.parent != self.folder or any((path / (name + '.json')).exists()
            for name in ('Expired', 'Rejected', 'Released', 'GuardExited', 'ProtocolError')):
            raise RuntimeError('custody lease is terminal or belongs to another gate')
        held = read(path / 'Held.json')
        if held['identity'] != self.identity or held['token'] != path.name or time.time() >= held['expires']:
            raise RuntimeError('custody lease is stale')
        return held

    def begin(self, path, cycle=0):
        self.check(path)
        publish(path / ('Begin' + str(cycle) + '.json'), dict(identity=self.identity, token=path.name))

    def rehold(self, path, cycle=0):
        self.check(path)
        publish(path / ('Rehold' + str(cycle) + '.json'), dict(identity=self.identity, token=path.name))
        self.wait(path, 'Reheld' + str(cycle + 1), self.check(path)['expires'] - time.time())

    def inspect(self, path):
        self.check(path)
        nonce = uuid.uuid4().hex
        publish(path / ('Inspect' + nonce + '.json'), dict(identity=self.identity, token=path.name))
        result = self.wait(path, 'Observed' + nonce, min(5, self.check(path)['expires'] - time.time()))
        self.check(path)
        return result

    def commit(self, path, cycle, transition):
        self.check(path)
        publish(path / ('Commit' + str(cycle) + '.json'), dict(transition, identity=self.identity, token=path.name))
        return self.wait(path, 'Committed' + str(cycle), min(10, self.check(path)['expires'] - time.time()))

    def finish(self, path):
        publish(path / 'Finish.json', dict(identity=self.identity, token=path.name))

    def wait(self, path, event, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if (path / (event + '.json')).exists():
                return read(path / (event + '.json'))
            if any((path / (name + '.json')).exists() for name in ('Expired', 'Rejected', 'GuardExited', 'ProtocolError')):
                raise RuntimeError('custody request did not reach ' + event)
            time.sleep(.05)
        raise TimeoutError('custody event wait expired: ' + event)
