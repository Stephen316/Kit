from hashlib import sha256
from pathlib import Path


# runtime reuse must bind every source copied into the account execution image
def ImageHashes() -> dict[str, str]:
    return {
        FileName: sha256(Path(FileName).read_bytes()).hexdigest()
        for FileName in (
            ".github/scripts/Review/Dockerfile",
            ".github/scripts/Review/Runtime/WriteTrust.cjs",
            ".github/scripts/Review/Runtime/InstallCatalog.cjs",
            ".github/scripts/Review/Bundle/Reader.cjs",
            ".github/scripts/Review/Bundle/References.cjs",
            ".github/scripts/Review/Bundle/BundlePath.cjs",
        )
    }
