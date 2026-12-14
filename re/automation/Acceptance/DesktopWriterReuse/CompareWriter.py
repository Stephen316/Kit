import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / name) for name in ("re/automation", "re/tooling/sw2026", "re", "src")]

from EncoderRoundTrip.DesktopBatch import source_plan
from EncoderRoundTrip.Pipeline import run_round_trip


def compare(directory):
    source = ROOT / "re/solidworks/measurements/2026/AutomationSemantics/Acceptance703/Writer/reconstruction.SLDPRT"
    _, _, _, _, snapshot = source_plan(ROOT, source, directory, cache_writer=True)
    options = {"dimension": "depth", "value_mm": 2.37}
    fingerprints = []
    for mode, cached in (("direct", None), ("reuse", snapshot)):
        manifest = run_round_trip(
            ROOT, source, directory / mode, "solidworks", options,
            native_locator_directory=r"C:\KitDesktopParity", writer_snapshot=cached,
        )
        if manifest["status"] != "awaiting_native":
            raise ValueError(f"{mode} candidate generation failed: {manifest}")
        fingerprints.append(manifest["run_fingerprint"])
    if fingerprints[0] != fingerprints[1]:
        raise ValueError("the reused decode changed the writer identity")
    for name in ("document.json", "edited-writer-input.json", "reconstruction-writer-input.json",
                 "edited.SLDPRT", "reconstruction.SLDPRT"):
        if (directory / "direct" / name).read_bytes() != (directory / "reuse" / name).read_bytes():
            raise ValueError(f"source reuse changed {name}")
    snapshot["path"].write_bytes(b"{}")
    changed = directory / "changed"
    refused = run_round_trip(ROOT, source, changed, "solidworks", options, writer_snapshot=snapshot)
    if (refused["source"]["status"], refused["source"]["reason"]) != (
        "rejected", "campaign writer neutral bytes changed"
    ) or any(changed.glob("*.SLDPRT")):
        raise ValueError("changed writer source was not rejected before generation")
    return {"fingerprint": fingerprints[0], "artifacts_equal": 5, "changed_source": "rejected"}


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve(strict=True))))
