import json
import math

from KnownWer import ReadRegular, Record


WINDOW_SECONDS = 600


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def identity(life):
    return (type(life.get('pid')) is int and life['pid'] > 0
            and type(life.get('created')) is int and life['created'] > 0
            and finite(life.get('started')) and finite(life.get('ended'))
            and life['started'] <= life['ended']
            and life['started'] - 1 <= life['created'] / 10000000 - 11644473600 <= life['ended'])


def confirmed_startup_exit(life):
    return (bool(life.get('failure')) and life.get('unexpected_native_exit') is True
            and life.get('attached') is None and life.get('exit_observed') is True
            and not life.get('timed_out') and not life.get('resource_stop')
            and not life.get('forced_stop') and identity(life))


def ExitWindow(progress, rows):
    found = {item['identity']: item for item in progress.get('startup_exit_observations', [])}
    for path, life, evidence in rows:
        if finite(life.get('ended')):
            pin = evidence['lifetime'] + '#' + evidence['lifetime_sha256']
            found[pin] = dict(identity=pin, ended=life['ended'])
    return sorted(found.values(), key=lambda item: (item['ended'], item['identity']))


def StartupRetry(capture, path, life, counts, progress, key, window):
    if (counts[key] != 1 or key in progress['crashed_jobs'] or not identity(life)
            or life.get('unexpected_native_exit') is not True or life.get('attached') is not None
            or life.get('exit_observed') is not True or life.get('timed_out')
            or life.get('resource_stop') or life.get('forced_stop')
            or not life.get('manifest_sha256') or not life.get('phase')):
        return None
    nearby = [item for item in window if abs(item['ended'] - life['ended']) <= WINDOW_SECONDS]
    if len(nearby) != 1:
        return None
    attempts = []
    for sibling in sorted(capture.glob('*/Lifetime.json')):
        other = json.loads(ReadRegular(sibling))
        if other.get('manifest_sha256') == life['manifest_sha256'] and other.get('phase') == life['phase']:
            attempts.append((sibling, other))
    if len(attempts) != 2 or not any(sibling == path for sibling, _ in attempts):
        return None
    retry, other = next(item for item in attempts if item[0] != path)
    if (not identity(other) or other.get('failure') or other.get('unexpected_native_exit')
            or other.get('timed_out') or other.get('resource_stop')
            or other.get('exit_observed') is not True or not finite(other.get('attached'))
            or not life['ended'] < other['started'] <= other['attached'] <= other['ended']
            or other['pid'] == life['pid'] or other['created'] == life['created']
            or other.get('native_exit_code') not in (None, 0)):
        return None
    return dict(policy='single_successful_startup_retry', window_seconds=WINDOW_SECONDS,
                lifetime=Record(path), retry=Record(retry), nearby_exits=nearby,
                crash_signature_required=False)
