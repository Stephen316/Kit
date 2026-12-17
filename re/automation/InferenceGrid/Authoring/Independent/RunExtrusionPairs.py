# SPDX-License-Identifier: MIT
"""Use the working SDK in a process separate from the retained training SDK."""
import json
import sys
from pathlib import Path
from hashlib import sha256

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from ProgressCapture import Worktree

if __name__=="__main__":
    spec,batch,registry=json.load(sys.stdin)
    reader=spec["working_reader"]
    root=Path(reader["root"]).resolve(strict=True)
    Worktree(root,reader["revision"])
    manifest=root/"re/automation/Corpus.json"
    if sha256(manifest.read_bytes()).hexdigest()!=reader["manifest_sha256"]:
        raise ValueError("working SDK manifest changed")
    sys.path.insert(0,str(root/"src"))
    import convert
    if not Path(convert.__file__).resolve().is_relative_to(root/"src"):
        raise ValueError("wrong working SDK")
    from WorkingExtrusionCapture import RunPairs
    RunPairs(spec,batch,registry)
    from WorkingBlind import ProcessBlind
    ProcessBlind(spec,batch,registry,working_root=root)
    Worktree(root,reader["revision"])
    print(json.dumps(batch["extrusions"],allow_nan=False))
