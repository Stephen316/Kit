import hashlib
import json
import pathlib
import sys
import threading
import time

from CustodyFiles import publish, read
from CustodyClient import CustodyClient


def pinned(path):
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def capture(packet):
    source = pathlib.Path(packet['source_root'])
    sys.path[:0] = [str(source / 're/automation'), str(source / 'src')]
    from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
    from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
    from EncoderRoundTrip.DesktopCapacity import memory_status
    folder = pathlib.Path(packet['output'])
    client = CustodyClient(pathlib.Path(packet['gate']))
    request = pathlib.Path(packet['request'])
    publish(folder / 'Ready.json', dict(at=time.time()))
    end = time.monotonic() + 60
    while not (folder / 'Run.json').exists():
        client.check(request)
        if time.monotonic() >= end:
            raise TimeoutError('canary start signal was not received')
        time.sleep(.05)
    client.check(request)
    samples = []
    stopped = threading.Event()
    errors = []

    def sample():
        while not stopped.is_set():
            try:
                samples.append(dict(at=time.time(), free_bytes=memory_status()['available_physical_bytes']))
            except Exception as error:
                errors.append(str(error))
            stopped.wait(1)

    samples.append(dict(at=time.time(), free_bytes=memory_status()['available_physical_bytes']))
    began = time.time()
    monitor = threading.Thread(target=sample, daemon=True)
    monitor.start()
    try:
        host = read(pathlib.Path(packet['host']['path']))
        if hashlib.sha256(pathlib.Path(packet['host']['path']).read_bytes()).hexdigest() != packet['host']['sha256']:
            raise ValueError('canary host changed')
        cases = read(pathlib.Path(packet['cases']['path']))
        if hashlib.sha256(pathlib.Path(packet['cases']['path']).read_bytes()).hexdigest() != packet['cases']['sha256']:
            raise ValueError('qualification roster changed')
        if len(cases) < host['desktop_workers'] or any(case['recipe'] != 'P02' for case in cases):
            raise ValueError('canary requires a full independent P02 qualification rung')
        reports = RunSolidBatch(cases, folder / 'Capture', host, packet['source_pin'],
                                WaitCheck=lambda: client.check(request))
        if any('native_rejection' in report for report in reports):
            raise ValueError('native qualification rejected a case')
        accepted = []
        for path in sorted((folder / 'Capture').glob('Case*/ConfiguredCase.json')):
            report = VerifySolid(read(path), path.parent)
            report_path = path.parent / 'RecoveryAccepted.json'
            publish(report_path, report)
            accepted.append(dict(configuration=pinned(path), report=pinned(report_path)))
        lives = [dict(pinned(path), attachment=pinned(path.parent / 'Attached.json'))
                 for path in sorted((folder / 'Capture').glob('*/Lifetime.json'))]
        ended = time.time()
    finally:
        stopped.set()
        monitor.join(timeout=5)
        samples.append(dict(at=time.time(), free_bytes=memory_status()['available_physical_bytes']))
        publish(folder / 'MemorySamples.json', samples)
    if errors or monitor.is_alive():
        raise ValueError('memory sampling failed: ' + str(errors))
    publish(folder / 'Measured.json', dict(started=began, ended=ended, cases=accepted, lifetimes=lives,
            schedule=pinned(folder / 'Capture/DesktopSchedule.json'), memory_samples=pinned(folder / 'MemorySamples.json')))


if __name__ == '__main__':
    capture(read(pathlib.Path(sys.argv[1])))
