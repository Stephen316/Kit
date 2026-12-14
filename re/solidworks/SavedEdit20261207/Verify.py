import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "re/automation")]
from convert import open_document
from NativeAcceptance.CompareDocument import CompareDocument

base = Path(__file__).resolve().parent
manifest = json.loads((base / "Manifest.json").read_text())
results = []
for case in manifest["cases"]:
    source = base / case["file"]
    measured = base / case["measurement"]
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    assert before == case["sha256"]
    assert hashlib.sha256(measured.read_bytes()).hexdigest() == case["measurement_sha256"]
    document = open_document(source, strict=True)
    checks = CompareDocument(document, json.loads(measured.read_text()), "solidworks")
    assert len(checks) == 23 and all(item["status"] == "passed" for item in checks), checks
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    results.append({"source_sha256": before, "phase": case["phase"], "checks": checks})
print(json.dumps({"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "cases": results, "native_runs": 0}, indent=2))
