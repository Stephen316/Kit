# SPDX-License-Identifier: MIT
import hashlib
import json
import math
import pathlib


def BuildBudget(records):
    observations = []
    for record in records:
        path = pathlib.Path(record['path'])
        if not path.is_absolute() or path.is_symlink() or path.is_junction() or path.resolve(strict=True) != path:
            raise ValueError('memory evidence must be an unchanged absolute regular path')
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != record['sha256']:
            raise ValueError('native group memory evidence changed')
        value = json.loads(raw)
        peak = value['tracked_working_set_bytes_peak']
        workers = value['max_native_attached']
        if type(peak) is not int or peak <= 0 or type(workers) is not int or not 3 <= workers <= 7 or value.get('monitor_error') is not None:
            raise ValueError('memory projection requires healthy measured concurrent native evidence')
        observations.append(dict(record, group_peak_bytes=peak, concurrent_workers=workers,
                                 per_worker_bytes=(peak * 5 + workers * 4 - 1) // (workers * 4)))
    if not observations:
        raise ValueError('native memory admission requires measured group evidence')
    return dict(schema_version=1, reserve_bytes=6 * 1024**3, safety_numerator=5,
                safety_denominator=4, per_worker_bytes=max(row['per_worker_bytes'] for row in observations),
                sealed_wait_seconds=600, observations=observations,
                scope='measured concurrent native group working set with twenty five percent margin')


def ProjectMemory(free_bytes, workers, budget):
    if type(free_bytes) is not int or free_bytes < 0 or type(workers) is not int or not 1 <= workers <= 7:
        raise ValueError('memory admission requires a measured byte count and supported worker count')
    if budget.get('schema_version') != 1 or budget.get('reserve_bytes') != 6 * 1024**3 or type(budget.get('per_worker_bytes')) is not int or budget['per_worker_bytes'] <= 0 or budget.get('sealed_wait_seconds') != 600 or budget.get('safety_numerator') != 5 or budget.get('safety_denominator') != 4:
        raise ValueError('invalid measured native memory admission policy')
    observations = budget.get('observations')
    if not isinstance(observations, list) or not observations:
        raise ValueError('memory projection lacks measured group provenance')
    estimates = []
    for row in observations:
        peak, count = row.get('group_peak_bytes'), row.get('concurrent_workers')
        if type(peak) is not int or peak <= 0 or type(count) is not int or not 3 <= count <= 7:
            raise ValueError('invalid measured concurrent group provenance')
        estimates.append((peak*5+count*4-1)//(count*4))
    if budget['per_worker_bytes'] != max(estimates):
        raise ValueError('memory estimate differs from its measured group evidence')
    required = budget['reserve_bytes'] + workers * budget['per_worker_bytes']
    return dict(free_bytes=free_bytes, workers=workers, per_worker_bytes=budget['per_worker_bytes'],
                reserve_bytes=budget['reserve_bytes'], required_bytes=required,
                projected_free_bytes=free_bytes-workers*budget['per_worker_bytes'], admitted=free_bytes >= required)


def LaunchMemory(entry, state, free_bytes, budget, now):
    if type(now) not in (int, float) or not math.isfinite(now):
        raise ValueError('memory wait requires a finite wall clock time')
    path = pathlib.Path(entry['run']) / 'SolidWorksHost.json'
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry['hashes']['SolidWorksHost.json']:
        raise ValueError('sealed launch host changed')
    workers = json.loads(raw).get('desktop_workers', 1)
    if workers == 7 and 'memory_admission' not in entry:
        raise ValueError('seven worker cohort lacks its sealed memory admission receipt')
    decision = ProjectMemory(free_bytes, workers, budget)
    if 'memory_admission' not in entry:
        decision.update(admitted=free_bytes >= budget['reserve_bytes'], legacy_sealed_host=True,
                        required_bytes=budget['reserve_bytes'])
    decision['cohort'] = entry['name']
    state['launch_memory_admission'] = decision
    waits = state.setdefault('memory_waits', {})
    if decision['admitted']:
        waits.pop(entry['name'], None)
        if state.get('memory_incident', {}).get('cohort') == entry['name']:
            state.pop('memory_incident')
        return True
    since = waits.setdefault(entry['name'], now)
    elapsed = max(0, now - since)
    state['admission_wait'] = 'waiting for measured native footprint plus six GiB reserve; sealed host preserved'
    if elapsed >= budget['sealed_wait_seconds']:
        state['memory_incident'] = dict(decision, since=since, elapsed_seconds=elapsed,
                                       reason='sealed memory admission exceeded ten minutes; operator repair required')
        state['admission_wait'] = state['memory_incident']['reason']
    return False


def HasCapturePause(entries):
    for entry in entries:
        if entry.get('historical'):
            continue
        run = pathlib.Path(entry['run'])
        if (run / 'CataloguePause.json').is_file():
            return True
        pools = run / 'State/pauses.json'
        if pools.is_file() and 'authoring-solidworks' in json.loads(pools.read_bytes()).get('pools', {}):
            return True
    return False


def GenerationMemory(state, decision, now):
    if type(now) not in (int, float) or not math.isfinite(now):
        raise ValueError('memory wait requires a finite wall clock time')
    state['memory_admission'] = decision
    if decision['selected'] is not None:
        state.pop('memory_generation_wait', None)
        if state.get('memory_incident', {}).get('cohort') == 'unsealed_successor':
            state.pop('memory_incident')
        return True
    since = state.setdefault('memory_generation_wait', now)
    state['admission_wait'] = 'no permitted host preserves six GiB projected free memory'
    if max(0, now-since) >= 600:
        state['memory_incident'] = dict(cohort='unsealed_successor', since=since,
                                       elapsed_seconds=max(0, now-since), decision=decision,
                                       reason='successor memory admission exceeded ten minutes; operator repair required')
        state['admission_wait'] = state['memory_incident']['reason']
    return False
