# SPDX-License-Identifier: MIT
"""Freeze disjoint P03 training and validation plans before capture."""
import json
from hashlib import sha256
from pathlib import Path

from BlindControlPair import SelectPair
from PlanChallenges import ReadBytes, Require
from ReplayRetained import SourceKey
from Records import digest


def ExposureDigest(exposed):
    result = sha256()
    for token in sorted(exposed):
        Require(isinstance(token, str), "invalid exposure token")
        data = token.encode("utf-8")
        result.update(len(data).to_bytes(8, "big"))
        result.update(data)
    return result.hexdigest()


def FreezePair(row, shape, exposed, claims, revision, build, destination):
    Require(isinstance(build, str) and build.strip() == build and bool(build), "exact native build required")
    path = Path(destination).absolute()
    Require(path.parent.resolve(strict=True) == path.parent and not path.is_symlink(), "redirected freeze path")
    initial = ReadBytes(row[0] / "AuthoringPlan.json")
    base = dict(version=1, revision=revision, build=build, shape=shape,
                source=list(SourceKey(row)), source_case_sha256=digest(row[2]), source_plan_sha256=sha256(initial).hexdigest(),
                exposed_sha256=ExposureDigest(exposed),
                claims_sha256=ExposureDigest(digest(c) for c in claims))
    if path.exists():
        Require(not path.is_symlink() and path.is_file(), "invalid existing freeze")
        existing = json.loads(path.read_text(encoding="utf-8"))
        Require(all(existing.get(k) == v for k, v in base.items()), "existing freeze conflicts with current inputs")
    training = SelectPair(row, shape, exposed, claims, revision)["cases"]
    reserved = set(exposed)
    reserved.update(t for candidate in training for t in candidate["tokens"])
    selected_claims = list(claims) + [candidate["selection"]["case"] for candidate in training]
    validation = SelectPair(row, shape, reserved, selected_claims, revision)["cases"]
    train_tokens = {t for c in training for t in c["tokens"]}
    valid_tokens = {t for c in validation for t in c["tokens"]}
    Require(train_tokens.isdisjoint(valid_tokens) and valid_tokens.isdisjoint(exposed), "role evidence overlaps")
    Require(ReadBytes(row[0] / "AuthoringPlan.json") == initial and digest(row[2]) == base["source_case_sha256"], "source plan changed")
    roles = dict(training=training, validation=validation)
    record = dict(base, roles=roles, case_sha256={role: [digest(c["selection"]["case"]) for c in cases]
                                                 for role, cases in roles.items()},
                  capture_authorized=False)
    record["freeze_sha256"] = digest(record)
    encoded = json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n"
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded)
    except FileExistsError:
        Require(not path.is_symlink() and path.is_file(), "invalid existing freeze")
        Require(path.read_text(encoding="utf-8") == encoded, "existing freeze conflicts with current inputs")
    return record



