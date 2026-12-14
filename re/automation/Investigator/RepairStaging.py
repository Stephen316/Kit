from CodecPromotion.Candidate import replacements
from Investigator.Privacy import public_text
from Investigator.Storage import digest, record, read
from Supervisor import lock
import os


def stage_candidate(folder, proposal, originals, sources):
    owner = {"workspace": str(sources.workspace.resolve()), "revision": sources.revision}
    folder = folder / "StageOwners" / digest(owner)
    folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    descriptor = lock(folder / "Staging.lock")
    try:
        binding = folder / "Owner.json"
        if binding.exists() and read(binding) != owner:
            raise ValueError("staging owner binding changed")
        record(binding, owner)
        return stage_owned(folder, proposal, originals, sources)
    finally:
        os.close(descriptor)


def stage_owned(folder, proposal, originals, sources):
    candidate = replacements(proposal["sources"], originals)
    changed = {path: text for path, text in candidate.items() if text != originals[path]}
    current = {}
    for path, text in changed.items():
        public_text(text)
        raw = sources.allowed(path, write=True).read_bytes()
        if digest(raw) not in {digest(originals[path].encode()), digest(text.encode())}:
            raise ValueError("staging recovery conflicts with an independent source edit")
        current[path] = raw
    for path, text in changed.items():
        journal = folder / "Staging" / (digest(path) + ".json")
        record(journal, {"path": path, "before_sha256": digest(originals[path].encode()),
                        "after_sha256": digest(text.encode()), "state": "applying"})
        raw = current[path]
        sources.edit(path, digest(raw), [{"start": 1, "end": len(raw.decode().splitlines()) + 1, "text": text}])
        record(journal, {"path": path, "before_sha256": digest(originals[path].encode()),
                        "after_sha256": sources.edits[path], "state": "staged"})
    record(folder / "Staged.json", {"source_edits": {path: sources.edits[path] for path in changed}})
    return {"stage_owner": folder.name, "staged_sha256": digest((folder / "Staged.json").read_bytes())}
