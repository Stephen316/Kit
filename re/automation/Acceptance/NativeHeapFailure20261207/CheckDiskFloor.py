import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
entry = ROOT / "re/automation/EncoderRoundTrip/DesktopDiskFloor.py"
output = Path(sys.argv[1]).resolve()
output.mkdir(exist_ok=False)
temporary = output / "Temp"
temporary.mkdir()
results = []
for name, value, temp, expected in [("unset", None, temporary, 0), ("valid", str(512 * 1024 * 1024), temporary, 0), ("malformed", "not-bytes", temporary, 2), ("too-small", "1", temporary, 2), ("reserve-unavailable", str(64 * 1024 * 1024 * 1024), temporary, 2), ("same-drive-temp", str(512 * 1024 * 1024), Path("C:/Users/jdhar/AppData/Local/Temp"), 2)]:
    environment = {**os.environ, "TEMP": str(temp), "TMP": str(temp)}
    environment.pop("KIT_DESKTOP_MIN_SYSTEM_FREE_BYTES", None)
    if value is not None:
        environment["KIT_DESKTOP_MIN_SYSTEM_FREE_BYTES"] = value
    result = subprocess.run([sys.executable, "-I", "-B", str(entry)], env=environment, capture_output=True, text=True, timeout=30)
    assert result.returncode == expected, result.stdout + result.stderr
    record = json.loads(result.stdout)
    assert record["native_launches"] == 0
    results.append({"case": name, "exit_code": result.returncode, "result": record})
(output / "Proof.json").write_text(json.dumps({"cases": results, "native_launches": 0, "scope": "real filesystem admission command; no native execution"}, indent=2))
print(json.dumps({"passed": len(results), "native_launches": 0}))
