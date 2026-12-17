import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from InferenceGrid.Authoring.RoutineFallback import FreshSolidHost, MarkFallback
from Processes import process_start
from Sessions import write_private


def refuses(action):
    try:
        action()
    except ValueError:
        return True
    raise AssertionError('unsafe routine fallback was accepted')


def main():
    directory = Path(sys.argv[1])
    queue_root = directory / 'SolidWorksQueue'
    generation = 'a' * 32
    queue = queue_root / generation
    queue.mkdir(parents=True)
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    try:
        created = int(process_start(child.pid).split(':', 1)[1])
        ready = {'pid': child.pid, 'created': created}
        owner = {'pid': child.pid, 'created': created,
            'owned_process_exit_observed': False, 'forced_owned_cleanup': True,
            'unrelated_processes_preserved': True,
            'existing_processes_before': [], 'existing_processes_after': []}
        write_private(queue / 'ready.json', ready)
        write_private(queue / 'first-owner.json', owner)
        write_private(queue_root / 'Active.json', {'generation': generation})
        alive_refused = refuses(lambda: MarkFallback(directory, 72))
        child.terminate()
        child.wait(timeout=10)
        assert MarkFallback(directory, 71) is False
        assert MarkFallback(directory, 72) is True
        assert MarkFallback(directory, 72) is True
        host = {'verification_mode': 'document_reopen', 'routine_queue': str(queue_root),
            'executable': 'installed.exe', 'interop_assembly': 'installed.dll'}
        effective = FreshSolidHost(host)
        assert effective['verification_mode'] == 'fresh_process'
        assert 'routine_queue' not in effective
        assert host['verification_mode'] == 'document_reopen'
        assert MarkFallback(directory, 1) is False
        owner['unrelated_processes_preserved'] = False
        write_private(queue / 'first-owner.json', owner)
        peer_refused = refuses(lambda: FreshSolidHost(host))
        owner['unrelated_processes_preserved'] = True
        owner['created'] += 1
        write_private(queue / 'first-owner.json', owner)
        identity_refused = refuses(lambda: MarkFallback(directory, 72))
        owner['created'] -= 1
        write_private(queue / 'first-owner.json', owner)
        changed = queue_root / ('b' * 32)
        changed.mkdir()
        write_private(changed / 'ready.json', ready)
        write_private(changed / 'first-owner.json', owner)
        write_private(queue_root / 'Active.json', {'generation': changed.name})
        repeated_refused = refuses(lambda: MarkFallback(directory, 72))
        print(json.dumps({'alive_refused': alive_refused, 'peer_refused': peer_refused,
            'identity_refused': identity_refused, 'repeated_owner_refused': repeated_refused,
            'fresh_process_fallback': True, 'forced_cleanup_stays_recorded': True,
            'unrelated_exit_status_refused': True}))
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=10)


if __name__ == '__main__':
    main()
