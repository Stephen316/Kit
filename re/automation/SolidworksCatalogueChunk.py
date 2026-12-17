import json
import os
from pathlib import Path


ENVIRONMENT = "KIT_SOLIDWORKS_CATALOGUE_CHUNK"
TERMINAL = {"completed", "failed", "rejected"}


def read_gate(store):
    setting = os.environ.get(ENVIRONMENT)
    if not setting:
        return None, None
    path = Path(setting)
    gate = json.loads(path.read_bytes())
    if gate["store"] != str(Path(store).resolve()):
        return None, None
    if type(gate["case_limit"]) is not int or not 1 <= gate["case_limit"] <= 60:
        raise ValueError("invalid native catalogue chunk case limit")
    return path, gate


def claim_jobs(store):
    _, gate = read_gate(store)
    if gate is None:
        return None
    return json.dumps(gate.get("jobs", []))


def select_cases(submissions, statuses, limit):
    groups = {}
    seen = set()
    for submission in submissions:
        capture = tuple(submission["capture"])
        cases = submission["samples"]
        if not capture or len(cases) != 1 or cases[0] in seen:
            raise ValueError("native catalogue case identities must be unique")
        seen.add(cases[0])
        decode = submission["decode"]
        if statuses[decode] not in TERMINAL and not any(
            statuses[job] in {"failed", "rejected"} for job in capture
        ):
            groups.setdefault(capture, []).append((cases[0], decode))
    cases = []
    jobs = set()
    for capture, members in groups.items():
        if len(members) > limit:
            raise ValueError("saved native capture group exceeds the catalogue chunk case limit")
        if len(cases) + len(members) > limit:
            break
        cases.extend(case for case, _ in members)
        jobs.update(capture)
        jobs.update(decode for _, decode in members)
    return cases, sorted(jobs)


def prepare_gate(store, submissions, *, document_stages=False):
    path, gate = read_gate(store)
    if gate is None:
        return
    from Ledger import Ledger
    from Sessions import write_private

    with Ledger(store) as ledger:
        statuses = dict(ledger.db.execute("SELECT id,state FROM jobs").fetchall())
    if document_stages:
        submissions = [
            entry for entry in submissions
            if any(statuses[job] not in TERMINAL | {"waiting_evidence"}
                   for job in [*entry["capture"], entry["decode"]])
        ]
    cases, jobs = select_cases(submissions, statuses, gate["case_limit"])
    write_private(path, {**gate, "cases": cases, "jobs": jobs})
