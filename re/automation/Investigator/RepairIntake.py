from pathlib import Path
import os
import secrets
from time import sleep

from GapRepair.Run import validate_profile
from CatalogueReplay import pinned_file
from Investigator.Privacy import check_public
from Investigator.Storage import authorize, digest, read, record
from Supervisor import Busy, lock
from GapRepair.CatalogueBinding import validate_catalogue


def load_requests(binding, depth=0):
    if binding is None:
        return None
    if depth > 8:
        raise ValueError("repair supplement lineage exceeds eight admissions")
    if set(binding) != {"manifest", "sha256"}:
        raise ValueError("repair intake requires an exact manifest pin")
    path = Path(binding["manifest"])
    if digest(path.read_bytes()) != binding["sha256"]:
        raise ValueError("repair intake manifest changed")
    value = read(path)
    if set(value) != {"schema", "profile", "pending", "catalogue", "reservations"} or value["schema"] != 1:
        raise ValueError("invalid repair intake manifest")
    validate_profile(value["profile"])
    check_public(value["profile"])
    catalogue = value["catalogue"]
    validate_catalogue(catalogue)
    if not isinstance(value["pending"], list) or not 0 <= len(value["pending"]) <= 100:
        raise ValueError("repair intake exceeds one hundred pending requests")
    if not isinstance(value["reservations"], list) or len(value["reservations"]) > 10000:
        raise ValueError("repair reservation intake exceeds its limit")
    reservations = set()
    for entry in value["reservations"]:
        if digest(Path(entry["request"]).read_bytes()) != entry["request_sha256"] or entry["request_sha256"] in reservations:
            raise ValueError("prior repair reservation changed or was duplicated")
        reservations.add(entry["request_sha256"])
    seen = set()
    for entry in value["pending"]:
        for name in ("request", "proposal", "group"):
            if digest(Path(entry[name]).read_bytes()) != entry[name + "_sha256"]:
                raise ValueError("repair request evidence changed")
        request, proposal, group = (read(Path(entry[name])) for name in ("request", "proposal", "group"))
        expected_catalogue = value["catalogue"]["sha256"]
        if "supplement" in entry:
            prior = load_requests(entry["supplement"], depth + 1)
            if ({key: item for key, item in prior["profile"].items() if key != "max_calls"} !=
                    {key: item for key, item in value["profile"].items() if key != "max_calls"}):
                raise ValueError("supplement changed the original approved profile")
            previous = [row for row in prior["pending"] if row["request_sha256"] == entry["request_sha256"]
                        and row["proposal_sha256"] == entry["proposal_sha256"]]
            if len(previous) != 1 or prior["catalogue"]["sha256"] == expected_catalogue:
                raise ValueError("supplement has no distinct snapshot and original proposal")
            if digest(read(Path(previous[0]["group"]))["rule"]) != digest(group["rule"]):
                raise ValueError("supplement changed the original repair rule")
            expected_catalogue = request["catalogue_sha256"]
        if "outcome" in entry:
            outcome_path = Path(entry["outcome"])
            if digest(outcome_path.read_bytes()) != entry["outcome_sha256"]:
                raise ValueError("repair outcome changed")
            outcome = read(outcome_path)
            if (outcome["status"] != "needs_evidence" or outcome["proposal_sha256"] != entry["proposal_sha256"]
                    or digest(Path(outcome["offline"]).read_bytes()) != outcome["offline_sha256"]
                    or read(Path(outcome["offline"]))["status"] != "needs_evidence"):
                raise ValueError("offline evidence need is not bound to the active candidate")
        if ((proposal.get("status") != "needs_evidence" and not (proposal.get("status") == "candidate" and "outcome" in entry)) or request["rule"] != digest(group["rule"])
                or request["catalogue_sha256"] != expected_catalogue
                or entry["request_sha256"] in seen or entry["request_sha256"] not in reservations):
            raise ValueError("repair request is duplicate or has no bound evidence need")
        check_public(request["finding"])
        seen.add(entry["request_sha256"])
    return value


def import_charges(shared, intake, authorization, stop):
    shared.mkdir(parents=True, mode=0o700, exist_ok=True)
    while True:
        try:
            descriptor = lock(shared / "Repair.lock")
            break
        except Busy:
            if stop():
                raise InterruptedError("paused while waiting to admit prior charges")
            sleep(0.25)
    try:
        import_locked(shared, intake)
        authorize(shared, authorization)
    finally:
        os.close(descriptor)


def import_locked(shared, intake):
    if intake is None:
        return
    for entry in intake["reservations"]:
        request = Path(entry["request"])
        if request.resolve().is_relative_to(shared.resolve()):
            continue
        target = shared / "ImportedGapRequests" / entry["request_sha256"] / "Request.json"
        if target.exists():
            if digest(target.read_bytes()) != entry["request_sha256"]:
                raise ValueError("imported prior charge changed")
        else:
            raw = request.read_bytes()
            if digest(raw) != entry["request_sha256"]:
                raise ValueError("prior charge changed during admission")
            target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            staged = target.with_name(".Import-" + secrets.token_hex(16))
            with staged.open("xb") as output:
                output.write(raw)
                output.flush()
                os.fsync(output.fileno())
            os.replace(staged, target)
        record(target.parent / "Origin.json", {"request": str(request), "sha256": entry["request_sha256"],
                                              "meaning": "prior reservation only; no new model call"})
