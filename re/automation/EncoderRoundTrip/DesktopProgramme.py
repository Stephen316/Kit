import argparse
import json
import math
from pathlib import Path
import sys
from subprocess import SubprocessError
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 're' / 'automation'))

from EncoderRoundTrip.DesktopRun.Handoff import accept_handoff, handoff_path, runtime_for
from EncoderRoundTrip.DesktopRun.BatchRun import recover, run_batch
from EncoderRoundTrip.DesktopRun.Journal import action, check_pins, digest, hold, read, revision, save


def options(argv):
    parser = argparse.ArgumentParser(description='Durable repeated native reader writer batches with draining controls', allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--accept-correction', type=Path, help='resume a blocked batch using a separate immutable accepted native correction report')
    parser.add_argument('--source', type=Path)
    parser.add_argument('--template', type=Path)
    parser.add_argument('--depth-mm', type=float, action='append')
    parser.add_argument('--batches', type=int, help='total admitted batch limit across resume')
    parser.add_argument('--max-seconds', type=int, help='drain after this invocation duration without cancelling active native work')
    mode = parser.add_mutually_exclusive_group()
    for flag in ('resume', 'pause', 'stop', 'status'):
        mode.add_argument('--' + flag, action='store_true')
    parsed, arguments = parser.parse_known_args(argv)
    if parsed.accept_correction is not None and not parsed.resume:
        parser.error('accept correction requires resume')
    if parsed.batches is not None and parsed.batches < 1 or parsed.max_seconds is not None and parsed.max_seconds < 1:
        parser.error('batch and duration limits must be positive')
    forbidden = {'--root', '--directory', '--output', '--source', '--template', '--depth-mm', '--retry-from', '--retry-sha256',
                 '--programme', '--pause', '--stop', '--resume', '--chunk-seconds', '--chunk-cases'}
    if any(value.split('=', 1)[0] in forbidden for value in arguments):
        parser.error('batch arguments cannot override saved programme ownership or inputs')
    return parsed, arguments


def prepare(args, arguments, directory):
    plan_path = directory / 'DesktopProgrammePlan.json'
    if args.resume:
        if arguments or any(value is not None for value in (args.source, args.template, args.depth_mm, args.batches, args.max_seconds)):
            raise ValueError('resume uses the immutable saved plan without new arguments')
        plan = read(plan_path)
        if Path(plan['root']) != args.root.resolve():
            raise ValueError('resume root differs from saved checkout')
        return plan
    if plan_path.exists():
        raise ValueError('existing programme requires resume')
    if not args.source or not args.template or not args.depth_mm or not 1 <= len(args.depth_mm) <= 128:
        raise ValueError('new programme requires source template and one to 128 depths')
    if any(not math.isfinite(value) or value <= 0 for value in args.depth_mm):
        raise ValueError('depth values must be finite and positive')
    root = args.root.resolve(strict=True)
    if root != ROOT:
        raise ValueError('root must identify this programme checkout')
    programme = root / 're' / 'automation' / 'EncoderRoundTrip' / 'Programme.py'
    source = args.source.resolve(strict=True)
    template = args.template.resolve(strict=True)
    if directory.is_relative_to(root) or source.is_relative_to(directory) or template.is_relative_to(directory):
        raise ValueError('programme output must be outside its checkout and input paths')
    plan = {'schema': 1, 'root': str(root), 'revision': revision(root), 'source': str(source),
            'source_sha256': digest(source), 'template': str(template), 'template_sha256': digest(template),
            'programme': str(programme), 'programme_sha256': digest(programme), 'depths_mm': args.depth_mm,
            'arguments': arguments, 'batches': args.batches, 'max_seconds': args.max_seconds}
    check_pins(plan)
    save(plan_path, plan, True)
    return plan


def execute(args, arguments):
    directory = args.directory.resolve()
    plan_path = directory / 'DesktopProgrammePlan.json'
    result_path = directory / 'DesktopProgrammeResult.json'
    if args.status or args.pause or args.stop:
        if not plan_path.is_file():
            raise ValueError('programme controls require an existing saved plan')
        if args.status:
            return read(result_path) if result_path.exists() else {'status': 'initializing'}
        name = 'Stop' if args.stop else 'Pause'
        save(directory / f'DesktopProgramme{name}.json', {'action': name.lower()})
        return {'status': 'draining_requested', 'action': name.lower()}
    if not args.resume and directory.exists():
        raise ValueError('new programme requires an unused directory')
    directory.mkdir(parents=True, exist_ok=True)
    with hold(directory):
        plan = prepare(args, arguments, directory)
        records = recover(directory)
        if (directory / 'DesktopProgrammeStop.json').exists():
            raise ValueError('stopped programme cannot be resumed')
        if args.accept_correction is not None:
            accept_handoff(plan, directory, records, args.accept_correction)
        if records and records[-1]['status'] not in {'passed', 'repaired'} and not handoff_path(directory, records[-1]['batch']).exists():
            return publish(directory, 'blocked', records, records[-1]['reason'])
        if args.resume:
            (directory / 'DesktopProgrammePause.json').unlink(missing_ok=True)
        runtime = runtime_for(plan, directory, records)
        started = time.monotonic()
        while True:
            requested = action(directory)
            if requested:
                return publish(directory, requested, records)
            if plan['batches'] is not None and len(records) >= plan['batches']:
                return publish(directory, 'completed', records)
            if plan['max_seconds'] is not None and time.monotonic() - started >= plan['max_seconds']:
                return publish(directory, 'paused', records, 'invocation duration reached after draining active batch')
            check_pins(runtime)
            save(directory / 'DesktopProgrammeRuntime.json', {'root': runtime['root'], 'revision': runtime['revision']})
            publish(directory, 'running', records)
            record = run_batch(runtime, directory, len(records) + 1)
            records.append(record)
            if record['status'] not in {'passed', 'repaired'}:
                return publish(directory, 'blocked', records, record['reason'])
            if record['status'] == 'repaired':
                runtime = runtime_for(plan, directory, records)


def publish(directory, status, records, reason=None):
    result = {'schema': 1, 'status': status, 'batches': len(records),
              'passed_batches': sum(row['status'] == 'passed' for row in records),
              'last_receipt': f'Batch{len(records):06}Receipt.json' if records else None,
              'plan_sha256': digest(directory / 'DesktopProgrammePlan.json'), 'reason': reason}
    save(directory / 'DesktopProgrammeResult.json', result)
    return result


def main(argv=None):
    try:
        args, arguments = options(argv)
        result = execute(args, arguments)
        print(json.dumps(result, sort_keys=True))
        return 2 if result['status'] == 'blocked' else 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, SubprocessError) as error:
        print(json.dumps({'status': 'failed', 'error': str(error)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
