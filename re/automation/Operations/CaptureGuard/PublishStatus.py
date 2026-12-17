import json
import pathlib
import sys
import time


def PublishStatus(status_path, state):
    temporary = pathlib.Path(status_path).with_suffix('.candidate.tmp')
    payload = json.dumps(state, indent=2)
    for attempt in range(20):
        try:
            temporary.write_text(payload)
            temporary.replace(status_path)
            return True
        except PermissionError as error:
            if attempt == 19:
                print(json.dumps({'event': 'status_publication_busy', 'path': str(status_path), 'error': repr(error), 'winerror': getattr(error, 'winerror', None), 'updated_at': state.get('updated_at')}), file=sys.stderr, flush=True)
                return False
            time.sleep(.1)
