from pathlib import Path
import subprocess
import sys
import time

from EncoderRoundTrip.DesktopRun.Handoff import next_runtime
from EncoderRoundTrip.DesktopRun.Journal import action, digest, read, save


def run_batch(plan, directory, index):
    output = directory / f'Batch{index:06}'
    log = directory / f'Batch{index:06}.log'
    receipt = directory / f'Batch{index:06}Receipt.json'
    if output.exists() or log.exists() or receipt.exists():
        raise ValueError('unsealed reader writer batch requires native owner inspection and a new programme directory')
    command = [sys.executable, '-B', plan['programme'], '--root', plan['root'],
               '--source', plan['source'], '--template', plan['template'], '--output', str(output)]
    for depth in plan['depths_mm']:
        command.extend(['--depth-mm', str(depth)])
    command.extend(plan['arguments'])
    started = time.monotonic()
    save(directory / 'DesktopProgrammeActive.json', {'batch': index, 'command': command, 'started_at': time.time()}, True)
    with log.open('xb') as stream:
        with subprocess.Popen(command, cwd=plan['root'], stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0,
                              start_new_session=sys.platform != 'win32') as child:
            while True:
                try:
                    code = child.wait(timeout=1)
                    break
                except subprocess.TimeoutExpired:
                    continue
                except KeyboardInterrupt:
                    save(directory / 'DesktopProgrammePause.json', {'action': 'pause'})
    result_path = output / 'BatchResult.json'
    correction = output / 'CodecCorrection' / 'Result.json'
    result = read(result_path) if result_path.exists() else {}
    status = 'passed' if code == 0 and result.get('status') == 'passed' else 'blocked'
    reason = None if status == 'passed' else 'finite reader writer batch did not pass'
    if correction.exists():
        status = 'blocked'
        reason = 'codec correction requires independent native acceptance'
        try:
            next_runtime(plan, output)
            status, reason = 'repaired', 'original batch failed and a separate native candidate was accepted'
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as failure:
            reason = str(failure)
    record = {'schema': 1, 'batch': index, 'plan_sha256': digest(directory / 'DesktopProgrammePlan.json'),
              'status': status, 'reason': reason, 'exit_code': code,
              'runtime_root': plan['root'], 'runtime_revision': plan['revision'], 'elapsed_seconds': round(time.monotonic() - started, 3),
              'result_sha256': digest(result_path) if result_path.exists() else None,
              'log_sha256': digest(log), 'correction_sha256': digest(correction) if correction.exists() else None,
              'requested_action': action(directory)}
    save(receipt, record, True)
    (directory / 'DesktopProgrammeActive.json').unlink()
    return record


def recover(directory):
    plan_hash = digest(directory / 'DesktopProgrammePlan.json')
    records = []
    for receipt in sorted(directory.glob('Batch*Receipt.json')):
        record = read(receipt)
        index = len(records) + 1
        if record['batch'] != index or receipt.name != f'Batch{index:06}Receipt.json' or record['plan_sha256'] != plan_hash:
            raise ValueError('reader writer receipt sequence or plan binding differs')
        output = directory / f'Batch{index:06}'
        for path, key in ((directory / f'Batch{index:06}.log', 'log_sha256'),
                          (output / 'BatchResult.json', 'result_sha256'),
                          (output / 'CodecCorrection' / 'Result.json', 'correction_sha256')):
            expected = record[key]
            if (digest(path) if path.exists() else None) != expected:
                raise ValueError('reader writer sealed batch evidence differs')
        records.append(record)
    active = directory / 'DesktopProgrammeActive.json'
    if active.exists():
        pending = read(active)['batch']
        if pending == len(records) and records:
            active.unlink()
        else:
            raise ValueError('interrupted reader writer batch requires native owner inspection and a new programme directory')
    return records
