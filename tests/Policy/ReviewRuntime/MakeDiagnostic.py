import hashlib as HashTools
import json as JsonTools
import sys as SysTools
from pathlib import Path


# recorded fixture delivery distinguishes accounting from model assessment in process verification
def MakeDiagnostic(TmpPath: Path) -> str:
    Fixture = TmpPath / "docker"
    _ = Fixture.write_text(
        "#!"
        + SysTools.executable
        + "\n"
        + Path(__file__).with_name("ReplayDocker.py").read_text()
    )
    Fixture.chmod(0o700)
    (TmpPath / "ReviewOutput").mkdir()
    (TmpPath / "ReviewInput/Bundle").mkdir(parents=True)
    (TmpPath / "ReviewCoverage").mkdir()
    (TmpPath / ".github/scripts/Review").mkdir(parents=True)
    (TmpPath / ".github/scripts/Review/Bundle").symlink_to(
        Path(__file__).resolve().parents[3] / ".github/scripts/Review/Bundle",
        target_is_directory=True,
    )
    Manifest = {
        "generated_unverified": [],
        "entries": [
            {"id": "first", "oid": "one", "type": "blob"},
            {"id": "second", "oid": "two", "type": "blob"},
        ],
        "blobs": {
            "one": {"bytes": 10, "sha256": "a" * 64},
            "two": {"bytes": 20, "sha256": "b" * 64},
        },
        "required": ["first", "second"],
    }
    ManifestRaw = JsonTools.dumps(Manifest).encode()
    Digest = HashTools.sha256(ManifestRaw).hexdigest()
    _ = (TmpPath / "ReviewInput/Bundle/Manifest.json").write_bytes(ManifestRaw)
    Records = [
        {"manifest": Digest},
        {"id": "first", "start": 0, "end": 10, "sha256": "a" * 64},
        {"id": "second", "start": 0, "end": 10, "sha256": "b" * 64},
    ]
    _ = (TmpPath / "ReviewCoverage/Reads.jsonl").write_text(
        "".join(JsonTools.dumps(Record) + "\n" for Record in Records)
    )
    return Digest
