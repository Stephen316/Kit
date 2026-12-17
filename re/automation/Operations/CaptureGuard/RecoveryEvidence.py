import hashlib
import json
import math
import pathlib
import subprocess
import time

from MemoryAdmission import BuildBudget, ProjectMemory
from ParallelHost import ReadHost


def ReadPinned(record):
    path = pathlib.Path(record['path'])
    if not path.is_absolute() or any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ValueError('recovery evidence must use absolute nonredirected paths')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record['sha256']:
        raise ValueError('recovery evidence hash changed')
    return json.loads(raw)


def Require(condition, reason):
    if not condition:
        raise ValueError(reason)


def CheckBoundary(boundary, owner, now):
    Require(boundary['owner'] == owner and boundary['mutex'] == 'Local\\KitResearchControllerOracle',
            'recovery boundary owner or mutex differs')
    Require(boundary['mutex_held'] is True and boundary['open_attempts'] == 0
            and boundary['native_processes'] == [] and boundary['launcher_held'] is True,
            'recovery requires launcher custody with zero open attempts and native processes')
    Require(type(boundary['at']) in (int, float) and math.isfinite(boundary['at'])
            and 0 <= now - boundary['at'] <= 5, 'recovery boundary observation is stale')


def CheckRecovery(record, previous, target, owner, boundary, free_bytes):
    receipt = ReadPinned(record)
    now = time.time()
    CheckBoundary(boundary, owner, now)
    Require(receipt['schema_version'] == 1 and receipt['previous_sha256'] == previous
            and receipt['host'] == target, 'recovery receipt is stale or targets another host')
    _, host = ReadHost(target)
    workers = host['desktop_workers']
    Require(workers in (5, 7) and receipt['workers'] == workers, 'unsupported recovery rung')
    source = pathlib.Path(receipt['source_root'])
    Require(source.is_absolute() and not source.is_symlink() and not source.is_junction(),
            'recovery source custody differs')
    pin = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True, timeout=30).strip()
    Require(pin == receipt['source_pin'] and pin != receipt['failed_source_pin'],
            'recovery requires a fresh exact fix-bearing source pin')
    Require(not subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=all'], text=True, timeout=30),
            'recovery source must be clean')
    fix = ReadPinned(receipt['fix_evidence'])
    Require(fix['source_pin'] == pin and fix['failure_lifetime_sha256'] == receipt['failure_lifetime_sha256']
            and fix['status'] == 'native_recovery_verified', 'fix-bearing recovery evidence is unproven')
    began, ended = receipt['started'], receipt['ended']
    Require(all(type(v) in (int, float) and math.isfinite(v) for v in (began, ended))
            and began < ended <= now and now - ended <= 3600, 'recovery measurement is stale')
    start = ReadPinned(receipt['boundary'])
    CheckBoundary(start, owner, began)
    Require(start['at'] <= began and start['source_pin'] == pin and start['host'] == target,
            'canary start boundary is not bound to source and host')
    schedule = ReadPinned(receipt['schedule'])
    Require(schedule['status'] == 'completed' and schedule['workers'] == workers
            and schedule['checkpoint_cases_reused'] == 0 and not schedule['rejected_cases'],
            'recovery schedule did not complete fresh cases')
    Require(began <= schedule['started'] < schedule['ended'] <= ended,
            'recovery schedule lies outside the measured interval')
    usage = schedule['utilization']
    Require(usage['monitor_error'] is None and usage['registration_timeouts'] == 0
            and usage['launch_failure'] is None and usage['max_native_attached_work'] == workers,
            'requested concurrent rung was not measured successfully')
    capture = pathlib.Path(receipt['schedule']['path']).parent
    roster = []
    group_pins = set()
    for group in schedule['groups']:
        Require(pathlib.Path(group['manifest']).name == group['manifest'], 'group manifest escapes capture')
        manifest = ReadPinned(dict(path=str(capture / group['manifest']), sha256=group['sha256']))
        Require(group['sha256'] not in group_pins and len(manifest['cases']) == group['case_count'],
                'recovery group roster repeats or differs')
        group_pins.add(group['sha256'])
        roster.extend(row['configuration'] for row in manifest['cases'])
    samples = ReadPinned(receipt['memory_samples'])
    Require(isinstance(samples, list) and len(samples) >= 2, 'memory samples are missing')
    Require(samples[0]['at'] <= began and samples[-1]['at'] >= ended,
            'memory samples do not bracket recovery')
    Require(all(type(s['free_bytes']) is int and s['free_bytes'] >= 1536 * 1024**2
                and math.isfinite(s['at']) for s in samples)
            and all(a['at'] < b['at'] and b['at'] - a['at'] <= 5 for a, b in zip(samples, samples[1:])),
            'memory sampling has a gap or crossed the hard floor')
    budget = BuildBudget(receipt['memory_observations'])
    Require(ProjectMemory(samples[0]['free_bytes'], workers, budget)['admitted']
            and ProjectMemory(free_bytes, workers, budget)['admitted'], 'projected six GiB reserve is not admitted')
    lives = [ReadPinned(row) for row in receipt['lifetimes']]
    Require({pathlib.Path(row['path']).resolve() for row in receipt['lifetimes']}
            == {path.resolve() for path in capture.glob('*/Lifetime.json')},
            'recovery omitted a raw lifetime or retry')
    Require(len(lives) >= workers * 2 and len({(v['pid'], v['created']) for v in lives}) == len(lives),
            'recovery lacks independent owned process lifetimes')
    Require(len(lives) == 2 * len(group_pins)
            and {(v['manifest_sha256'], v['phase']) for v in lives}
            == {(pin, phase) for pin in group_pins for phase in ('first', 'second')},
            'recovery lacks exact first and second lifetime coverage')
    for row, life in zip(receipt['lifetimes'], lives, strict=True):
        attachment = ReadPinned(row['attachment'])
        Require(life.get('failure') is None and life.get('timed_out', False) is False
                and life.get('unexpected_native_exit', False) is False
                and life.get('resource_stop') is None and life.get('resource_monitor_error') is None
                and life.get('retry_kind') is None and life.get('exit_wait_timeouts', 0) == 0
                and life['forced_stop'] is True and life['exit_observed'] is True
                and life['exit_code'] == 1 and life.get('worker_exit_code', 0) == 0
                and attachment['pid'] == life['pid'] and attachment['created'] == life['created']
                and attachment['nonce'] == life['nonce']
                and all(type(life[k]) in (int, float) and math.isfinite(life[k]) for k in ('started', 'attached', 'ended'))
                and began <= life['started'] <= life['attached'] <= life['ended'] <= ended,
                'recovery contains an unsuccessful native lifetime')
    Require(max(sum(v['attached'] <= point < v['ended'] for v in lives)
                for point in (v['attached'] for v in lives)) == workers,
            'lifetime intervals do not prove the requested concurrent rung')
    from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
    Require(pathlib.Path(VerifySolid.__code__.co_filename).resolve().is_relative_to(source.resolve()),
            'numerical verifier must come from the pinned recovery source')
    cases = receipt['cases']
    Require(len(cases) >= workers, 'recovery lacks a full rung of fresh P02 cases')
    Require(schedule['cases'] == len(cases) == len(roster)
            and len(set(roster)) == len(roster)
            and {str(pathlib.Path(row['configuration']['path']).resolve()) for row in cases}
            == {str(pathlib.Path(path).resolve()) for path in roster},
            'recovery case roster differs from the complete schedule')
    identities = set()
    used = set()
    for case in cases:
        configured = ReadPinned(case['configuration'])
        Require(configured['recipe'] == 'P02', 'recovery canary must use P02 qualification cases')
        identity = hashlib.sha256(json.dumps(configured, sort_keys=True).encode()).hexdigest()
        Require(identity not in identities, 'recovery repeats a case')
        identities.add(identity)
        accepted = VerifySolid(configured, pathlib.Path(case['configuration']['path']).parent)
        Require(accepted == ReadPinned(case['report']) and accepted['verification_mode'] == 'fresh_process',
                'recovery report differs from independently replayed numerical acceptance')
        for native_owner in accepted['native_owners']:
            identity = native_owner['pid'], native_owner['created']
            Require(identity in {(v['pid'], v['created']) for v in lives}
                    and native_owner.get('forced_owned_cleanup') is True
                    and native_owner.get('exit_method') == 'owned_force_stop'
                    and native_owner['lifetime'] == next(v for v in lives if (v['pid'], v['created']) == identity),
                    'accepted case lacks the exact successful planned owned stop')
            used.add(identity)
    Require(used == {(v['pid'], v['created']) for v in lives}, 'unaccounted recovery process')
    return receipt
