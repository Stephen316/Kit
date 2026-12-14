# SPDX-License-Identifier: MIT
import ctypes
from ctypes import wintypes
import os
from threading import Thread
from time import time

from Sessions import write_private


# unbounded native output must not exhaust the capture disk
LIMIT = 1024 * 1024


# separate drainers preserve evidence without blocking a noisy native process
class BoundedStream:

    # each stream needs its own pipe and independently bounded output
    def __init__(self, path):
        self.path = path
        self.saved = 0
        self.discarded = 0
        self.error = None
        source, target = os.pipe()
        self.writer = os.fdopen(target, 'wb', buffering=0)
        self.thread = Thread(target=self.drain, args=(source,), daemon=True)
        self.thread.start()

    # continued draining prevents a full pipe from stalling native startup
    def drain(self, source):
        try:
            try:
                output = self.path.open('xb', buffering=0)
            except Exception as error:
                self.error = str(error)
                output = None
            with os.fdopen(source, 'rb', buffering=0) as stream:
                while True:
                    data = stream.read(65536)
                    if not data:
                        break
                    part = data[:max(0, LIMIT - self.saved)]
                    if output is not None:
                        try:
                            output.write(part)
                            self.saved += len(part)
                        except Exception as error:
                            self.error = str(error)
                            output.close()
                            output = None
                    self.discarded += len(data) - len(part) if output is not None else len(data)
        except Exception as error:
            self.error = str(error)
        finally:
            if output is not None:
                output.close()

    # incomplete streams must remain distinguishable from empty native output
    def snapshot(self):
        return {'saved_bytes': self.saved, 'discarded_bytes': self.discarded,
            'complete': not self.thread.is_alive(), 'error': self.error}


# the held process handle binds exit timing to the original process instance
def exit_time(handle):
    from ApplicationWorkers.WindowsIdentity import GET_PROCESS_TIMES
    values = [wintypes.FILETIME() for _ in range(4)]
    if not GET_PROCESS_TIMES(handle, *[ctypes.byref(value) for value in values]):
        raise ctypes.WinError(ctypes.get_last_error())
    value = (values[1].dwHighDateTime << 32) | values[1].dwLowDateTime
    if not value:
        raise ValueError('process exit time unavailable')
    return value / 10000000 - 11644473600


# a bounded application log search preserves potentially relevant crash evidence
def events(exit_seconds):
    import datetime
    import win32evtlog
    start = datetime.datetime.fromtimestamp(exit_seconds - 30, datetime.timezone.utc).isoformat()
    end = datetime.datetime.fromtimestamp(exit_seconds + 30, datetime.timezone.utc).isoformat()
    query = ("*[System[TimeCreated[@SystemTime >= '%s' and @SystemTime <= '%s'] "
        "and (Provider[@Name='Application Error'] or Provider[@Name='Windows Error Reporting'])]]") % (start, end)
    handle = win32evtlog.EvtQuery('Application', win32evtlog.EvtQueryChannelPath | win32evtlog.EvtQueryReverseDirection, query)
    found = []
    scanned = 0
    try:
        while scanned < 200 and len(found) < 20:
            batch = win32evtlog.EvtNext(handle, min(20, 200 - scanned), 1000)
            if not batch:
                break
            for event in batch:
                try:
                    scanned += 1
                    xml = win32evtlog.EvtRender(event, win32evtlog.EvtRenderEventXml)
                    if 'sldworks' in xml.lower() and len(found) < 20:
                        found.append({'xml': xml[:65536], 'truncated': len(xml) > 65536})
                finally:
                    event.Close()
    finally:
        handle.Close()
    return {'window_seconds': 30, 'scanned': scanned, 'matches': found,
        'scan_limit_reached': scanned >= 200, 'match_limit_reached': len(found) >= 20}


# capture timing before cleanup closes the owned process handle
def observe_exit(cad, started):
    record = {'pid': cad.pid, 'exit_code': cad.poll(), 'observed_at': time(), 'started': started}
    try:
        record['exit_time'] = exit_time(cad.handle)
        record['elapsed_seconds'] = record['exit_time'] - started
    except Exception as error:
        record['exit_time_error'] = f'{type(error).__name__}: {error}'
    return record


# event lookup failures must remain visible alongside startup evidence
def record_exit(folder, record):
    if 'exit_time' in record:
        try:
            record['application_events'] = events(record['exit_time'])
        except Exception as error:
            record['event_query_error'] = f'{type(error).__name__}: {error}'
    write_private(folder / 'StartupFailure.json', record)
