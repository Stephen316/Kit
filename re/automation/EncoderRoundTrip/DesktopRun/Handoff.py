import json
from pathlib import Path
import subprocess
import sys

from EncoderRoundTrip.DesktopRun.Journal import check_pins, digest, read, save


def next_runtime(plan, output, correction=None):
    check_pins(plan)
    correction = Path(correction) if correction is not None else output / 'CodecCorrection' / 'Result.json'
    report = read(correction)
    deployment = report.get('deployment') or {}
    if report.get('status') != 'completed' or report.get('native_acceptance') != 'established':
        raise ValueError('codec correction requires independent native acceptance')
    if report.get('base') != plan['revision'] or report.get('failure_sha256') != digest(correction.parent / 'Failure.json') or read(correction.parent / 'Failure.json') != read(output / 'BatchResult.json'):
        raise ValueError('codec correction does not bind this failed batch and runtime')
    if deployment.get('status') != 'accepted' or deployment.get('native_acceptance') != 'established':
        raise ValueError('codec deployment is not accepted')
    checkout = Path(deployment['checkout']).resolve(strict=True)
    relative = Path(deployment['source_relative'])
    source = Path(deployment['source']).resolve(strict=True)
    if relative.is_absolute() or source != (checkout / relative).resolve() or not source.is_relative_to(checkout):
        raise ValueError('codec deployment source is outside its candidate checkout')
    if deployment['source_sha256'] != plan['source_sha256'] or deployment['template_sha256'] != plan['template_sha256']:
        raise ValueError('codec deployment changed the programme source or template')
    native = correction.parent / 'NativeAcceptance'
    batch = read(native / 'BatchResult.json')
    if sorted(row['depth_mm'] for row in batch['trials']) != sorted(plan['depths_mm']):
        raise ValueError('candidate native acceptance did not measure the programme depth cohort')
    verifier = Path(plan['root']) / 're/automation/EncoderRoundTrip/CandidateDeployment.py'
    checked = subprocess.run([sys.executable, '-B', str(verifier), '--check-native', str(native),
                              '--revision', deployment['revision'], '--trials', str(len(plan['depths_mm']))],
                             capture_output=True, text=True, timeout=180, check=False)
    if checked.returncode or json.loads(checked.stdout) != deployment['evidence']:
        raise ValueError('candidate native acceptance evidence did not verify')
    programme = checkout / 're/automation/EncoderRoundTrip/Programme.py'
    result = {**plan, 'root': str(checkout), 'revision': deployment['revision'], 'source': str(source),
              'template': str(Path(deployment['template']).resolve(strict=True)),
              'programme': str(programme), 'programme_sha256': digest(programme)}
    check_pins(result)
    return result


def handoff_path(directory, index):
    return directory / f'Batch{index:06}Handoff.json'


def accept_handoff(plan, directory, records, report):
    if not records or records[-1]['status'] != 'blocked':
        raise ValueError('a supplemental correction requires the last sealed blocked batch')
    index = records[-1]['batch']
    runtime = runtime_for(plan, directory, records[:-1])
    report = Path(report).resolve(strict=True)
    candidate = next_runtime(runtime, directory / f'Batch{index:06}', report)
    value = {'schema': 1, 'batch': index, 'report': str(report), 'report_sha256': digest(report),
             'receipt_sha256': digest(directory / f'Batch{index:06}Receipt.json'),
             'revision': candidate['revision'], 'root': candidate['root']}
    save(handoff_path(directory, index), value, True)


def runtime_for(plan, directory, records):
    runtime = plan
    for record in records:
        if record['runtime_root'] != runtime['root'] or record['runtime_revision'] != runtime['revision']:
            raise ValueError('sealed batch runtime does not match the candidate handoff chain')
        index = record['batch']
        output = directory / f'Batch{index:06}'
        if record['status'] == 'repaired':
            runtime = next_runtime(runtime, output)
        elif handoff_path(directory, index).exists():
            handoff = read(handoff_path(directory, index))
            if handoff['batch'] != index or handoff['report_sha256'] != digest(handoff['report']) or handoff['receipt_sha256'] != digest(directory / f'Batch{index:06}Receipt.json'):
                raise ValueError('supplemental candidate handoff evidence differs')
            runtime = next_runtime(runtime, output, Path(handoff['report']))
            if handoff['revision'] != runtime['revision'] or handoff['root'] != runtime['root']:
                raise ValueError('supplemental candidate runtime differs')
    return runtime
