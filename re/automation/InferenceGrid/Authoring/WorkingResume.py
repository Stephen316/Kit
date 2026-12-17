# SPDX-License-Identifier: MIT
"""Resume only a complete strict part read. Learning and capture admission stay live."""
from contextlib import contextmanager, closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess


def Runner(root,revision):
    def Git(*args):
        return subprocess.check_output(["git","-C",str(root),*args])
    if (Git("rev-parse","HEAD").decode().strip()!=revision or
            Git("status","--porcelain","--untracked-files=all","--","re/automation","src")):
        raise ValueError("working runner revision or sources changed")


@contextmanager
def Ownership(run):
    with closing(sqlite3.connect(run/"WorkingOwner.sqlite3",timeout=0,isolation_level=None)) as db:
        try:
            db.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as exc:
            raise ValueError("working run already owned or unavailable") from exc
        yield


def Fingerprint(value):
    return sha256(json.dumps(value,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()


def Recover(folder,binding,digest):
    path=folder/"StrictRead.json"
    target=folder/"document.json"
    if not path.is_file() or path.is_symlink() or target.is_symlink():
        return None
    try:
        record=json.loads(path.read_bytes())
        payload=record["payload"]
        if record["sha256"]!=Fingerprint(payload) or payload["binding"]!=binding:
            return None
        if digest(target)!=payload["document"] or digest(Path(binding["source"]))!=binding["sha256"]:
            return None
        return payload["metadata"]
    except (ValueError,TypeError,KeyError,OSError):
        return None


def Seal(folder,binding,metadata,save,digest):
    if digest(Path(binding["source"]))!=binding["sha256"]:
        raise ValueError("source changed before strict read checkpoint")
    payload=dict(binding=binding,metadata=metadata,document=digest(folder/"document.json"))
    save(folder/"StrictRead.json",dict(payload=payload,sha256=Fingerprint(payload)))
