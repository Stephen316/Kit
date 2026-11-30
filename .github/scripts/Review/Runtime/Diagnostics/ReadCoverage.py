import hashlib as HashTools
import json as JsonTools
from pathlib import Path

from Runtime.Diagnostics.ReadRanges import ReadRanges


# ledger counts describe recorded delivery only and never substitute for the independent approval validator
def ReadCoverage(Digest: str) -> dict[str, object]:
    try:
        if (
            Path("ReviewInput/Bundle/Manifest.json").stat().st_size > 134217728
            or Path("ReviewCoverage/Reads.jsonl").stat().st_size > 134217728
        ):
            return {"status": "unavailable"}
        ManifestRaw = Path("ReviewInput/Bundle/Manifest.json").read_bytes()
        if HashTools.sha256(ManifestRaw).hexdigest() != Digest:
            return {"status": "unavailable"}
        Manifest = JsonTools.loads(ManifestRaw)
        LedgerRaw = Path("ReviewCoverage/Reads.jsonl").read_bytes()
        if not LedgerRaw.endswith(b"\n"):
            return {"status": "unavailable"}
        Records = [JsonTools.loads(LineText) for LineText in LedgerRaw.splitlines()]
        if Records[0] != {"manifest": Digest}:
            return {"status": "unavailable"}
        Entries = {Entry["id"]: Entry for Entry in Manifest["entries"]}
        Ranges, ReadCount = ReadRanges(Records[1:], Entries, Manifest["blobs"])
        FullCount = 0
        for Source in Manifest["required"]:
            Entry = Entries[Source]
            Cursor = 0
            Reads = sorted(Ranges.get(Entry["oid"], []))
            for Start, Finish in Reads:
                if Start > Cursor:
                    break
                Cursor = max(Cursor, Finish)
            if Reads and Cursor == Manifest["blobs"][Entry["oid"]]["bytes"]:
                FullCount += 1
        return {
            "status": "recorded",
            "required_sources": len(Manifest["required"]),
            "fully_read_sources": FullCount,
            "read_calls": ReadCount,
        }
    except (OSError, ValueError, KeyError, IndexError, TypeError, RecursionError):
        return {"status": "unavailable"}
