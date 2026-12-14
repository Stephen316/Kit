import hashlib
import json
import os
import subprocess
import shutil
import secrets
from datetime import datetime, timezone
from pathlib import Path
from time import sleep

from InferenceInputs import read_file
from InferenceInputs import parse_metadata
from Supervisor import Busy, lock


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(value):
    return hashlib.sha256(value if isinstance(value, bytes) else encoded(value)).hexdigest()


def git(root, *args, timeout=120, env=None):
    executable = "C:/Program Files/Git/cmd/git.exe" if os.name == "nt" else shutil.which("git")
    return subprocess.check_output([executable, "-c", "core.longpaths=true", "-C", str(root), *args],
                                   timeout=timeout, env=env).decode("utf-8").strip()


def record(path, value):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    content = encoded(value)
    if len(content) > 16 * 1024 * 1024:
        raise ValueError("investigator record exceeds 16 MiB")
    staged = path.with_name("." + path.name + "." + secrets.token_hex(8))
    descriptor = os.open(staged, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "wb") as output:
        output.write(content)
        output.flush()
        os.fsync(output.fileno())
    os.replace(staged, path)


def read(path, limit=16 * 1024 * 1024):
    return parse_metadata(read_file(Path(path), limit))


def now():
    return datetime.now(timezone.utc).isoformat()


def authorize(shared, authorization):
    if (not isinstance(authorization, dict) or set(authorization) != {"mode", "total_calls", "basis", "approved_at"}
            or authorization["mode"] not in {"unlimited", "limited"}
            or not isinstance(authorization["basis"], str) or not authorization["basis"].strip()
            or not isinstance(authorization["approved_at"], str)
            or (authorization["mode"] == "unlimited" and authorization["total_calls"] is not None)
            or (authorization["mode"] == "limited" and (type(authorization["total_calls"]) is not int or authorization["total_calls"] < 1))):
        raise ValueError("explicit operator authorization is required")
    datetime.fromisoformat(authorization["approved_at"])
    shared = Path(shared)
    shared.mkdir(parents=True, mode=0o700, exist_ok=True)
    path = shared / "Authorizations" / (digest(authorization) + ".json")
    if not path.exists():
        record(path, {"authorization": authorization, "recorded_at": now(),
                      "prior_charges": len(list(shared.rglob("Request.json")))})
    elif read(path)["authorization"] != authorization:
        raise ValueError("authorization journal mismatch")
    return digest(authorization)


def reserve(shared, folder, authorization, stop):
    shared = Path(shared)
    shared.mkdir(parents=True, mode=0o700, exist_ok=True)
    while True:
        if stop():
            raise InterruptedError("investigation paused before model reservation")
        try:
            descriptor = lock(shared / "Repair.lock")
            break
        except Busy:
            sleep(0.25)
    try:
        authorize(shared, authorization)
        if not Path(folder).resolve().is_relative_to(shared.resolve()):
            raise ValueError("decision charges must stay in the cumulative shared ledger")
        prior = list(shared.rglob("Request.json"))
        if authorization["mode"] != "unlimited" and len(prior) >= authorization["total_calls"]:
            raise ValueError("approved cumulative model allowance is exhausted")
        request = folder / "Request.json"
        if request.exists():
            raise ValueError("reserved model request cannot be retried without its saved response")
        folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        record(request, {"schema": 1, "kind": "research_agent_decision", "charge": len(prior) + 1,
                         "authorization_sha256": digest(authorization), "reserved_at": now()})
        return len(prior) + 1
    finally:
        os.close(descriptor)
