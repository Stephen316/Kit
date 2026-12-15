import collections
import datetime
import hashlib
import json
import math
import pathlib
import os
import secrets
import time

from HostJournal import CommitHost, Publish
from KnownWer import MatchCxpa, MatchWer, ReadRegular, Record
from MemoryAdmission import ProjectMemory
from SuccessfulStartup import ExitWindow, StartupRetry, confirmed_startup_exit


def FailureRows(capture):
    rows = []
    for path in sorted(capture.glob('*/Lifetime.json')):
        raw = ReadRegular(path)
        life = json.loads(raw)
        if not life.get('failure') or life.get('attached') is not None:
            continue
        reason = None
        if life.get('unexpected_native_exit'):
            reason = 'native exit before attachment' if confirmed_startup_exit(life) else 'unconfirmed or interrupted startup failure'
        if reason:
            rows.append((path, life, dict(reason=reason, lifetime=str(path), lifetime_sha256=hashlib.sha256(raw).hexdigest())))
    return rows


def JobKey(capture, life):
    return str(capture) + ':' + str(life.get('manifest_sha256')) + ':' + str(life.get('phase'))


def KnownRetry(host, capture, path, life, counts, progress, cxpa_roots=None):
    key = JobKey(capture, life)
    if (counts[key] != 1 or key in progress['crashed_jobs'] or not life.get('unexpected_native_exit')
            or life.get('exit_observed') is not True or life.get('timed_out') or life.get('resource_stop')
            or not life.get('manifest_sha256') or not life.get('phase')):
        return None
    retry = SuccessfulRetry(capture,path,life)
    if retry is None:
        return None
    match = MatchWer(life, host.receipt.parent, roots=host.wer_roots, event_files=host.event_files)
    if match is None:
        match = MatchCxpa(life, host.receipt.parent, roots=cxpa_roots)
    return None if match is None else dict(match, retry=retry)


def SuccessfulRetry(capture,path,life):
    if not life.get('manifest_sha256') or not life.get('phase'):
        return None
    successes=[]
    for retry in sorted(capture.glob('*/Lifetime.json')):
        other = json.loads(ReadRegular(retry))
        if (retry != path and other.get('manifest_sha256') == life['manifest_sha256']
                and other.get('phase') == life['phase'] and not other.get('failure')
                and other.get('attached') is not None and other.get('exit_observed') is True
                and type(other.get('started')) in (int, float) and type(life.get('ended')) in (int, float)
                and other['started'] > life['ended'] and other.get('pid') != life.get('pid')):
            successes.append(Record(retry))
    return successes[0] if len(successes)==1 else None


def Transition(host, entry, selected, evidence, kind, floor=None):
    current = host.policy[host.rungs[0]] if host.fallback is None else host.fallback['selected']
    receipt = dict(schema_version=3, kind=kind, cohort=entry['name'],
        at=datetime.datetime.now(datetime.timezone.utc).isoformat(), previous=current,
        failed_host=entry.get('generated_host'), selected=selected, evidence=evidence,
        incident_needs_repair=(host.fallback or {}).get('incident_needs_repair', False) or selected == host.policy['serial'] and kind == 'qualifying_exit',
        return_to_five='withheld until native recovery evidence exists',
        automatic_promotion='one rung per 12 clean batches through seven subject to measured memory',
        history=[] if host.fallback is None else [host.fallback])
    if host.fallback is not None and 'observation_floor' in host.fallback:
        receipt['observation_floor'] = host.fallback['observation_floor']
    if host.fallback is not None and 'repair_receipt' in host.fallback:
        receipt['repair_receipt'] = host.fallback['repair_receipt']
    if floor is not None:
        receipt['observation_floor'] = floor
    if kind == 'qualifying_exit' and host.receipt.exists():
        archive = host.receipt.with_name('ParallelHostFallback.' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
        with archive.open('xb') as output:
            output.write(ReadRegular(host.receipt))
    CommitHost(host, receipt)


def PriorFailures(fallback):
    found = set()
    while fallback is not None:
        evidence = fallback.get('evidence', {})
        if 'lifetime_sha256' in evidence and 'lifetime' in evidence:
            found.add(evidence['lifetime'] + '#' + evidence['lifetime_sha256'])
        found.update(evidence.get('handled_lifetimes', []))
        history = fallback.get('history', [])
        fallback = history[0] if history else None
    return found


def ObserveHost(host, entries, *, free_memory_bytes=None, budget=None):
    current = host.policy[host.rungs[0]] if host.fallback is None else host.fallback['selected']
    progress_path = host.receipt.with_name('ParallelHostProgress.json')
    if progress_path.exists():
        raw_progress = ReadRegular(progress_path)
        progress = json.loads(raw_progress)
    else:
        raw_progress = None
        progress = dict(schema_version=1, selected=current, activated=time.time(), clean_batches=[],
                        handled_lifetimes=[], crashed_jobs=[], last_ended=0)
    if progress['selected'] != current:
        progress.update(selected=current, clean_batches=[], activated=time.time())
    handled = set(progress['handled_lifetimes']) | PriorFailures(host.fallback)
    changed = raw_progress is None
    schedules = []
    for entry in entries:
        if entry.get('historical') or entry.get('generated_host') not in host.policy.values():
            continue
        run = pathlib.Path(entry['run']).absolute()
        for root in (run / 'NativeAttempts', run / 'Catalogue/NativeAttempts'):
            for schedule in root.glob('*/Capture/DesktopSchedule.json'):
                raw = ReadRegular(schedule)
                report = json.loads(raw)
                ended = report.get('ended')
                order = ended if type(ended) in (int, float) and math.isfinite(ended) else 0
                schedules.append((order, str(schedule), entry, schedule, raw, report))
    for order, _, entry, schedule, raw, report in sorted(schedules, key=lambda row: (row[0], row[1])):
        current = host.policy[host.rungs[0]] if host.fallback is None else host.fallback['selected']
        actual = entry['generated_host']
        actual_index = next(i for i, name in enumerate(host.rungs) if host.policy[name] == actual)
        current_index = next(i for i, name in enumerate(host.rungs) if host.policy[name] == current)
        if actual_index < current_index:
            continue
        floor = (host.fallback or {}).get('observation_floor')
        if floor is not None and (not order or order <= floor):
            continue
        rows = FailureRows(schedule.parent)
        confirmed = [(path, life, evidence) for path, life, evidence in rows if confirmed_startup_exit(life)]
        window = ExitWindow(progress, confirmed)
        if window != progress.get('startup_exit_observations', []):
            progress['startup_exit_observations'] = window
            changed = True
        counts = collections.Counter()
        for path in schedule.parent.glob('*/Lifetime.json'):
            life = json.loads(ReadRegular(path))
            if life.get('failure'):
                counts[JobKey(schedule.parent, life)] += 1
        fresh = [(path, life, evidence) for path, life, evidence in rows
                 if evidence['lifetime'] + '#' + evidence['lifetime_sha256'] not in handled]
        unresolved_pins = {item['lifetime'] + '#' + item['lifetime_sha256']
                           for item in progress.get('unconfirmed_startup_failures', [])}
        uncertain = [(path, life, evidence) for path, life, evidence in rows
                     if not confirmed_startup_exit(life)
                     and evidence['lifetime'] + '#' + evidence['lifetime_sha256'] not in unresolved_pins]
        if uncertain:
            for path, life, evidence in uncertain:
                evidence.update(schedule=str(schedule), schedule_sha256=hashlib.sha256(raw).hexdigest())
            progress.setdefault('unconfirmed_startup_failures', []).extend(evidence for _, _, evidence in uncertain)
            handled.update(evidence['lifetime'] + '#' + evidence['lifetime_sha256'] for _, _, evidence in uncertain)
            progress['handled_lifetimes'] = sorted(handled)
            progress['known_lifetimes'] = [pin for pin in progress.get('known_lifetimes', []) if pin not in handled or pin not in {evidence['lifetime'] + '#' + evidence['lifetime_sha256'] for _, _, evidence in uncertain}]
            progress['clean_batches'] = []
            if order:
                progress['last_ended'] = max(progress['last_ended'], order)
            changed = True
        fresh = [(path, life, evidence) for path, life, evidence in fresh if confirmed_startup_exit(life)]
        if fresh:
            # SOLIDWORKS startup exits are random and the capture retries them, so none lowers the worker rung;
            # memory admission remains the only concurrency limit.
            known = []
            for path, life, evidence in fresh:
                evidence.update(schedule=str(schedule), schedule_sha256=hashlib.sha256(raw).hexdigest())
                known.append(dict(evidence, successful_startup_retry=StartupRetry(
                    schedule.parent, path, life, counts, progress, JobKey(schedule.parent, life), window)))
            pins = [evidence['lifetime'] + '#' + evidence['lifetime_sha256'] for _, _, evidence in fresh]
            # The rung is unchanged, so the exits go to progress; a fallback transition per exit would nest
            # receipts until the guard could no longer parse its own state.
            progress.setdefault('ignored_startup_exits', []).extend(known)
            progress.setdefault('known_lifetimes',[]).extend(item['lifetime']+'#'+item['lifetime_sha256'] for item in known)
            progress['crashed_jobs'].extend(JobKey(schedule.parent, life) for _, life, _ in fresh)
            handled.update(pins)
            progress['handled_lifetimes'] = sorted(handled)
            changed = True
        if any(not confirmed_startup_exit(life) for _, life, _ in rows):
            continue
        if any(evidence['lifetime']+'#'+evidence['lifetime_sha256'] not in progress.get('known_lifetimes',[]) for _,_,evidence in rows):
            continue
        if actual != current or not order or order <= progress['activated'] or order <= progress['last_ended']:
            continue
        progress['last_ended'] = order
        changed = True
        if (report.get('status') != 'completed' or report.get('rejected_cases') != {}
                or report.get('checkpoint_cases_reused', 0) != 0):
            progress['clean_batches'] = []
            continue
        lives = [(path,json.loads(ReadRegular(path))) for path in schedule.parent.glob('*/Lifetime.json')]
        unhealthy=False
        for path,life in lives:
            if life.get('failure'):
                identity=str(path)+'#'+Record(path)['sha256']
                recovered=(identity in progress.get('known_lifetimes',[]) and confirmed_startup_exit(life)) or (life.get('unexpected_native_exit') is False and life.get('exit_observed') is True and not life.get('timed_out') and not life.get('resource_stop') and not life.get('forced_stop') and SuccessfulRetry(schedule.parent,path,life) is not None)
                unhealthy |= not recovered
            else:
                unhealthy |= (life.get('attached') is None or life.get('exit_observed') is not True
                              or bool(life.get('timed_out')) or bool(life.get('resource_stop'))
                              or bool(life.get('forced_stop')))
        if not lives or unhealthy:
            progress['clean_batches'] = []
            changed = True
            continue
        progress['clean_batches'].append(dict(path=str(schedule), sha256=hashlib.sha256(raw).hexdigest(), ended=order,
            lifetimes=[Record(path) for path in sorted(schedule.parent.glob('*/Lifetime.json'))]))
        changed = True
        progress['clean_batches'] = progress['clean_batches'][-12:]
        changed |= RecoverHost(host, progress, free_memory_bytes, budget)
    changed |= RecoverHost(host, progress, free_memory_bytes, budget)
    if changed:
        Publish(progress_path, progress, expected=None if raw_progress is None else hashlib.sha256(raw_progress).hexdigest())


def RepairHost(host, record, *, reset_progress=True):
    if host.fallback is None or not host.fallback.get('incident_needs_repair') and host.fallback['selected'] != host.policy['serial']:
        raise ValueError('no serial incident awaits a repair receipt')
    if Record(record['path']) != record:
        raise ValueError('repair receipt changed')
    repair = json.loads(ReadRegular(record['path']))
    previous = hashlib.sha256(ReadRegular(host.receipt)).hexdigest()
    if (repair.get('kind') != 'host_incident_repair' or repair.get('previous_sha256') != previous
            or not repair.get('owner') or not repair.get('reason') or not repair.get('evidence')):
        raise ValueError('repair receipt must bind the current incident and retained evidence')
    for item in repair['evidence']:
        if Record(item['path']) != item:
            raise ValueError('repair evidence changed')
    receipt = dict(host.fallback, kind='recorded_incident_repair', incident_needs_repair=False,
                   repair_receipt=record, history=[host.fallback],
                   at=datetime.datetime.now(datetime.timezone.utc).isoformat())
    CommitHost(host, receipt)
    progress_path = host.receipt.with_name('ParallelHostProgress.json')
    if reset_progress and progress_path.exists():
        raw = ReadRegular(progress_path)
        progress = json.loads(raw)
        progress.update(clean_batches=[], activated=time.time())
        Publish(progress_path, progress, expected=hashlib.sha256(raw).hexdigest())
    return receipt


def RecoverHost(host, progress, free_memory_bytes, budget):
    if host.fallback is None or len(progress['clean_batches']) < 12:
        return False
    current = host.fallback['selected']
    index = next(i for i, name in enumerate(host.rungs) if host.policy[name] == current)
    if index == 0:
        return False
    batches = progress['clean_batches']
    for batch in batches:
        for item in [batch, *batch['lifetimes']]:
            if Record(item['path'])['sha256'] != item['sha256']:
                raise ValueError('clean recovery evidence changed')
    if host.fallback.get('incident_needs_repair') or current == host.policy['serial'] and not host.fallback.get('repair_receipt'):
        previous = hashlib.sha256(ReadRegular(host.receipt)).hexdigest()
        repair = dict(kind='host_incident_repair', owner='clean_batch_probation',
            reason='twelve consecutive source bound clean batches with no qualifying exit',
            previous_sha256=previous, evidence=[item for batch in batches for item in [dict(path=batch['path'], sha256=batch['sha256']), *batch['lifetimes']]])
        folder = host.receipt.parent / 'ParallelHostRepairReceipts'
        folder.mkdir(exist_ok=True)
        raw = json.dumps(repair, indent=2).encode()
        path = folder / (hashlib.sha256(raw).hexdigest()+'.json')
        if path.exists() and ReadRegular(path) != raw:
            path = folder / (hashlib.sha256(raw).hexdigest()+'.'+secrets.token_hex(8)+'.json')
        if not path.exists():
            with path.open('xb') as output:
                output.write(raw)
                output.flush()
                os.fsync(output.fileno())
        RepairHost(host, Record(path), reset_progress=False)
    selected = host.policy[host.rungs[index-1]]
    workers = json.loads(ReadRegular(selected['path']))['desktop_workers']
    if budget is None or free_memory_bytes is None:
        decision = dict(admitted=False, reason='fresh measured memory and budget are required', workers=workers)
    else:
        decision = ProjectMemory(free_memory_bytes, workers, budget)
    evidence = dict(required_batches=12, clean_batches=batches,
        repair_receipt=host.fallback.get('repair_receipt'), memory_admission=decision, target=selected)
    entry = dict(name='clean_batch_probation', generated_host=current)
    if not decision['admitted']:
        prior = host.fallback
        if prior.get('kind') == 'recovery_memory_refusal' and prior['evidence'].get('target') == selected:
            return False
        Transition(host, entry, current, evidence, 'recovery_memory_refusal')
        return True
    Transition(host, entry, selected, evidence, 'clean_batch_recovery', floor=progress['last_ended'])
    progress.update(selected=selected, clean_batches=[], activated=time.time())
    return True
