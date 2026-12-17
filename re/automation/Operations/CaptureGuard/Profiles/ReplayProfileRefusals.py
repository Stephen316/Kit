import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from CaptureTools.Catalogue.SolidWorks.StartupProfile import CurrentSid, ReadStartup


root = Path(sys.argv[1]).absolute()
root.mkdir()
tool = Path(__file__).with_name('CaptureProfile.py')
sid = CurrentSid()
before = ReadStartup()
host = root / 'Host.json'
host.write_text(json.dumps({'native_environment': {}}))
for name, capture, interactive, diagnostic in (
    ('SharedProfile', sid, sid, 'requires a separate capture account'),
    ('WrongAccount', 'S-1-5-21-1-2-3-1002', 'S-1-5-21-1-2-3-1003', 'run preparation as the interactive owner'),
    ('InvalidSid', 'invalid', sid, 'ConvertStringSidToSid'),
):
    output = root / name
    result = subprocess.run([sys.executable, '-B', str(tool), 'prepare', '--host', str(host),
                             '--capture-sid', capture, '--interactive-sid', interactive,
                             '--directory', str(output)], capture_output=True, text=True, timeout=30)
    assert result.returncode != 0, name
    assert diagnostic in result.stderr, (name,result.stderr)
    assert not output.exists(), name
    assert ReadStartup() == before, name
    print('passed capture profile refusal',name)
print('passed 3 profile process refusals without registry mutation')
