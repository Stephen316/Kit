import datetime
import hashlib
import json
import os
import pathlib

from RecoveryEvidence import CheckRecovery


def PromoteHost(host, recovery, *, owner, inspect_boundary, free_memory, publish_transition=None):
    raw = host.receipt.read_bytes()
    previous = json.loads(raw)
    if previous != host.fallback:
        raise ValueError('fallback changed since this policy owner loaded it')
    index = next(i for i, name in enumerate(host.rungs) if host.policy[name] == previous['selected'])
    if index == 0 or host.rungs[index - 1] not in ('parallel', 'expanded'):
        raise ValueError('recovery can lift only three to five or five to seven')
    target = host.policy[host.rungs[index - 1]]
    prior_pin = hashlib.sha256(raw).hexdigest()
    receipt = CheckRecovery(recovery, prior_pin, target, owner, inspect_boundary(), free_memory())
    if previous.get('evidence', {}).get('lifetime_sha256') != receipt['failure_lifetime_sha256']:
        raise ValueError('recovery does not repair the recorded incident')
    transition = dict(schema_version=4, at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      kind='measured_recovery', previous=previous['selected'], selected=target,
                      previous_sha256=prior_pin, history=[previous], recovery=recovery,
                      evidence=previous['evidence'], observation_floor=receipt['ended'],
                      incident_needs_repair=False)
    payload = json.dumps(transition, sort_keys=True, indent=2).encode()
    pin = hashlib.sha256(payload).hexdigest()
    archive = host.receipt.parent / 'ParallelHostTransitions'
    archive.mkdir(exist_ok=True)
    if archive.is_symlink() or archive.is_junction():
        raise ValueError('transition archive custody changed')
    path = archive / (pin + '.json')
    pending = host.receipt.with_name('ParallelHostFallback.recovery.next.json')
    if path.exists() or pending.exists():
        raise ValueError('recovery transition exists; inspect interrupted publication without deleting evidence')
    CheckRecovery(recovery, prior_pin, target, owner, inspect_boundary(), free_memory())
    if host.receipt.read_bytes() != raw:
        raise ValueError('fallback changed before recovery publication')
    original = archive / (prior_pin + '.json')
    if original.exists():
        if original.read_bytes() != raw:
            raise ValueError('original fallback archive changed')
    else:
        with original.open('xb') as output:
            output.write(raw)
            output.flush()
            os.fsync(output.fileno())
    for destination in (path, pending):
        with destination.open('xb') as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
    if host.receipt.read_bytes() != raw:
        raise ValueError('fallback changed during recovery publication; retain pending evidence')
    from RecoveryEvidence import CheckBoundary
    import time
    CheckBoundary(inspect_boundary(), owner, time.time())
    if publish_transition is None:
        pending.replace(host.receipt)
    else:
        publish_transition(dict(previous_sha256=prior_pin, sha256=pin))
    host.fallback = transition
    return dict(path=str(path), sha256=pin, selected=target)
