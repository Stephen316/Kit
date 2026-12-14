import collections
import datetime
import hashlib
import json
import pathlib
import time

from HostJournal import CommitHost
from HostRecovery import JobKey, KnownRetry
from KnownWer import ReadRegular, Record
from MemoryAdmission import ProjectMemory


def ReclassifyHost(host, record, *, free_memory_bytes=None, budget=None):
    if Record(record['path']) != record or host.fallback is None:
        raise ValueError('reclassification receipt changed or lacks a predecessor')
    request = json.loads(ReadRegular(record['path']))
    previous = hashlib.sha256(ReadRegular(host.receipt)).hexdigest()
    if (request.get('kind') != 'historical_host_reclassification' or request.get('previous_sha256') != previous
            or not request.get('owner') or not request.get('reason') or not request.get('drops')):
        raise ValueError('reclassification must bind the current unchanged history and review owner')
    # Drops after the latest reclassification or recovery are judged from that checkpoint, and its observation
    # floor is kept so the guard then evaluates every failure it skipped while the ceiling was wrongly lowered.
    chain = []
    base = None
    node = host.fallback
    while node:
        if node.get('kind') in ('clean_batch_recovery', 'measured_recovery', 'historical_host_reclassification'):
            base = node
            break
        evidence = node.get('evidence', {})
        # Only qualifying exits lowered the ceiling; known retry records keep it and must not be replayed as drops.
        if node.get('kind', 'qualifying_exit') == 'qualifying_exit' and evidence.get('lifetime_sha256'):
            chain.append(node)
        history = node.get('history', [])
        node = history[0] if history else None
    drops = {node['evidence']['lifetime_sha256']: node for node in chain}
    validated = []
    seen = set()
    for candidate in request['drops']:
        pin = candidate['lifetime']['sha256']
        if pin not in drops or pin in seen:
            raise ValueError('reclassification names an unknown or duplicate historical drop')
        seen.add(pin)
        original = drops[pin]['evidence']
        if candidate.get('classification') == 'ignored_startup_exit':
            handled_lifetimes = original.get('handled_lifetimes', [])
            if (Record(candidate['lifetime']['path']) != candidate['lifetime']
                    or original['lifetime'] + '#' + original['lifetime_sha256'] not in handled_lifetimes):
                raise ValueError('reclassification evidence changed')
            for handled in handled_lifetimes:
                handled_path, handled_pin = handled.rsplit('#', 1)
                if Record(handled_path)['sha256'] != handled_pin:
                    raise ValueError('reclassification evidence changed')
                life = json.loads(ReadRegular(pathlib.Path(handled_path)))
                if not life.get('failure') or life.get('unexpected_native_exit') is not True or life.get('attached') is not None:
                    raise ValueError('historical drop handled a failure that is not a startup exit')
            if candidate['schedule']['sha256'] != original['schedule_sha256'] or Record(candidate['schedule']['path']) != candidate['schedule']:
                raise ValueError('reclassification evidence changed')
            validated.append(dict(original=original, cohort=drops[pin]['cohort'], kind='ignored_startup_exit',
                                  proof=dict(handled_lifetimes=original.get('handled_lifetimes', []),
                                             schedule=candidate['schedule'])))
            continue
        # A drop marks every fresh failure of its batch handled; reclassifying it must not forgive an unproven one.
        forgiven = {original['lifetime'] + '#' + original['lifetime_sha256']} | {
            known['lifetime'] + '#' + known['lifetime_sha256'] for known in original.get('known_signature_retries', [])}
        if set(original.get('handled_lifetimes', [])) - forgiven:
            raise ValueError('historical drop also handled failures that reclassification would not prove')
        for item in (candidate['lifetime'], candidate['schedule']):
            if Record(item['path']) != item:
                raise ValueError('reclassification evidence changed')
        if candidate['schedule']['sha256'] != original['schedule_sha256']:
            raise ValueError('historical schedule copy differs from original drop')
        path = pathlib.Path(candidate['lifetime']['path'])
        if path.parent.parent / 'DesktopSchedule.json' != pathlib.Path(candidate['schedule']['path']):
            raise ValueError('historical retry roster has the wrong schedule owner')
        life = json.loads(ReadRegular(path))
        if candidate.get('classification') == 'non_exit_startup_observation':
            if (life.get('unexpected_native_exit') is not False or life.get('exit_observed') is not True
                    or life.get('forced_stop') is not True or life.get('native_exit_code') is not None):
                raise ValueError('historical observation does not prove a planned owned cleanup rather than an unexpected exit')
            validated.append(dict(original=original, cohort=drops[pin]['cohort'],
                kind='non_exit_startup_observation', proof=dict(lifetime=candidate['lifetime'], schedule=candidate['schedule'])))
            continue
        for item in (candidate['report'], candidate['event']):
            if Record(item['path']) != item:
                raise ValueError('historical WER binding changed')
        cxpa = candidate.get('classification') == 'known_cxpa_retry'
        counts = collections.Counter()
        for sibling in path.parent.parent.glob('*/Lifetime.json'):
            other = json.loads(ReadRegular(sibling))
            if other.get('failure'):
                counts[JobKey(path.parent.parent, other)] += 1
        prior_roots, prior_events = host.wer_roots, host.event_files
        try:
            host.wer_roots = [] if cxpa else [pathlib.Path(candidate['report']['path']).parent.parent]
            host.event_files = [] if cxpa else [candidate['event']['path']]
            match = KnownRetry(host, path.parent.parent, path, life, counts, dict(crashed_jobs=[]),
                               cxpa_roots=[pathlib.Path(candidate['report']['path']).parent] if cxpa else [])
        finally:
            host.wer_roots, host.event_files = prior_roots, prior_events
        if match is None or match['report']['sha256'] != candidate['report']['sha256']:
            raise ValueError('historical drop lacks an exact WER bound successful single retry')
        validated.append(dict(original=original, cohort=drops[pin]['cohort'],
                              kind='known_cxpa_retry' if cxpa else 'known_signature_retry', proof=match))
    effective = host.policy[host.rungs[0]] if base is None else base['selected']
    incident = base is not None and base.get('incident_needs_repair', False)
    for node in reversed(chain):
        if node['evidence']['lifetime_sha256'] in seen:
            continue
        failed = node.get('failed_host', node.get('previous'))
        index = next(i for i, name in enumerate(host.rungs) if host.policy[name] == failed)
        target = host.policy[host.rungs[min(index+1, len(host.rungs)-1)]]
        current_index = next(i for i, name in enumerate(host.rungs) if host.policy[name] == effective)
        target_index = next(i for i, name in enumerate(host.rungs) if host.policy[name] == target)
        effective = host.policy[host.rungs[max(current_index, target_index)]]
        incident |= effective == host.policy['serial']
    decisions = []
    start = next(i for i, name in enumerate(host.rungs) if host.policy[name] == effective)
    for name in host.rungs[start:]:
        workers = json.loads(ReadRegular(host.policy[name]['path']))['desktop_workers']
        decision = (dict(admitted=False, reason='fresh measured memory and budget are required', workers=workers)
            if budget is None or free_memory_bytes is None else ProjectMemory(free_memory_bytes, workers, budget))
        decisions.append(dict(decision, host=host.policy[name], informational=True))
    receipt = dict(schema_version=3, kind='historical_host_reclassification', selected=effective,
        previous=host.fallback['selected'], incident_needs_repair=incident, reclassification_receipt=record,
        at=datetime.datetime.now(datetime.timezone.utc).isoformat(), reclassified_drops=validated,
        repair_receipt=record if not incident else None, history=[host.fallback],
        return_to_five='withheld until native recovery evidence exists',
        memory_admission=decisions,
        ceiling='evidence derived; memory is applied only at each selection and never latches',
        observation_floor=time.time() if base is None else base['observation_floor'],
        automatic_promotion='one rung per 12 clean batches through seven subject to measured memory')
    CommitHost(host, receipt)
    return receipt
