import pathlib
import sqlite3
import time

from CustodyFiles import safe_path

launcher = None


def open_attempts(home, entries):
    runs = {safe_path(entry['run']) for entry in entries}
    runs.update(path.parent.parent for path in safe_path(home).glob('Run*/Store/ledger.sqlite3'))
    total = 0
    for run in sorted(runs):
        path = safe_path(run / 'Store/ledger.sqlite3')
        for retry in range(3):
            connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=3)
            try:
                rows = connection.execute('SELECT COUNT(*) FROM attempts WHERE ended IS NULL').fetchall()
                total += rows[0][0]
                break
            except sqlite3.OperationalError as error:
                if 'locked' not in str(error).lower() or retry == 2:
                    raise
            finally:
                connection.close()
            time.sleep(.1)
    return total


class BoundaryMutex:
    def __init__(self, name):
        import win32event
        self.api = win32event
        self.name = name
        self.handle = win32event.CreateMutex(None, False, name)
        self.held = False

    def acquire(self, timeout_ms=0):
        if self.held:
            return True
        result = self.api.WaitForSingleObject(self.handle, timeout_ms)
        if result == self.api.WAIT_ABANDONED:
            self.api.ReleaseMutex(self.handle)
            raise RuntimeError('abandoned custody mutex requires owner audit')
        if result == self.api.WAIT_OBJECT_0:
            self.held = True
        return self.held

    def release(self):
        if self.held:
            self.api.ReleaseMutex(self.handle)
            self.held = False

    def close(self):
        self.release()
        self.handle.Close()
