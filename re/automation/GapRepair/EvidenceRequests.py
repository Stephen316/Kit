import argparse
from pathlib import Path

from Investigator.Storage import digest, read, record
from GapRepair.Run import validate_profile
from GapRepair.CatalogueBinding import bind_catalogue


def export_requests(scope, profile, catalogue, store, output):
    settings = validate_profile(read(profile))
    catalogue_binding = bind_catalogue(catalogue, store)
    report = read(catalogue)
    pending = []
    reservations = []
    for request in sorted([*scope.glob("*/Request.json"), *scope.glob("*/Retry-*/Request.json")]):
        reservations.append({"request": str(request.resolve()), "request_sha256": digest(request.read_bytes())})
    for group in sorted(scope.glob("*/Group.json")):
        folder = group.parent
        attempts = [folder / "Request.json", *sorted(folder.glob("Retry-*/Request.json"))]
        attempts = [request for request in attempts if request.is_file()]
        if not attempts:
            continue
        request = attempts[-1]
        proposal = request.parent / "Proposal.json"
        if not proposal.is_file():
            continue
        outcome = None
        status = read(proposal).get("status")
        if status == "candidate":
            outcome_path = folder / "Outcome.json"
            if outcome_path.is_file():
                outcome_value = read(outcome_path)
                if outcome_value.get("proposal_sha256") != digest(proposal.read_bytes()):
                    raise ValueError("active repair outcome differs from its proposal")
                if outcome_value.get("status") == "needs_evidence":
                    outcome = {"outcome": str(outcome_path.resolve()), "outcome_sha256": digest(outcome_path.read_bytes())}
            else:
                matched = []
                for offline_path in folder.glob("Offline-*.json"):
                    offline = read(offline_path)
                    for reader in (scope.parent / "Baseline").glob("*"):
                        expected = digest([reader.name, read(group), read(proposal),
                                           read(request)["catalogue_sha256"], offline.get("image")])
                        if offline_path.name == "Offline-" + expected + ".json":
                            matched.append((offline_path, offline))
                if len(matched) > 1:
                    raise ValueError("legacy active candidate has ambiguous offline outcome bindings")
                if matched and matched[0][1].get("status") == "needs_evidence":
                    offline_path = matched[0][0]
                    outcome_path = output.parent / "OutcomeSnapshots" / (digest([str(proposal), digest(proposal.read_bytes())]) + ".json")
                    record(outcome_path, {"status": "needs_evidence", "proposal_sha256": digest(proposal.read_bytes()),
                        "offline": str(offline_path.resolve()), "offline_sha256": digest(offline_path.read_bytes())})
                    outcome = {"outcome": str(outcome_path.resolve()), "outcome_sha256": digest(outcome_path.read_bytes())}
                elif not matched and any(read(path).get("status") == "needs_evidence" for path in folder.glob("Offline-*.json")):
                    raise ValueError("legacy candidate needs an exact active offline outcome binding before export")
        if status != "needs_evidence" and outcome is None:
            continue
        original = read(request)
        if original["catalogue_sha256"] != digest(catalogue.read_bytes()):
            continue
        pending.append({"request": str(request.resolve()), "request_sha256": digest(request.read_bytes()),
                        "proposal": str(proposal.resolve()), "proposal_sha256": digest(proposal.read_bytes()),
                        "group": str(group.resolve()), "group_sha256": digest(group.read_bytes()),
                        **(outcome or {})})
    value = {"schema": 1, "profile": settings, "pending": pending, "reservations": reservations,
             "catalogue": catalogue_binding}
    record(output, value)
    record(scope / "Intakes" / digest(value) / "EvidenceRequests.json", value)
    return {"manifest": str(output.resolve()), "sha256": digest(output.read_bytes()), "requests": len(pending)}


def export_supplement(scope, profile, catalogue, store, output, prior_path=None):
    prior_path = prior_path or scope / "EvidenceRequests.json"
    if not prior_path.is_file():
        return None
    from Investigator.RepairIntake import load_requests
    original = read(prior_path)
    archive = scope / "Intakes" / digest(original) / "EvidenceRequests.json"
    record(archive, original)
    prior_binding = {"manifest": str(archive.resolve()), "sha256": digest(archive.read_bytes())}
    prior = load_requests(prior_binding)
    identity = digest(catalogue.read_bytes())
    if identity == prior["catalogue"]["sha256"]:
        return None
    settings = validate_profile(read(profile))
    if {key: value for key, value in settings.items() if key != "max_calls"} != {key: value for key, value in prior["profile"].items() if key != "max_calls"}:
        raise ValueError("supplement changed the approved repair scope")
    groups = scope / "Supplemental" / identity
    pending = []
    for entry in prior["pending"]:
        key = read(Path(entry["request"]))["rule"]
        group = groups / key / "Group.json"
        if group.is_file():
            pending.append({**entry, "group": str(group.resolve()), "group_sha256": digest(group.read_bytes()),
                            "supplement": prior_binding})
    if not pending:
        return None
    catalogue_binding = bind_catalogue(catalogue, store)
    value = {"schema": 1, "profile": settings, "pending": pending, "reservations": prior["reservations"],
             "catalogue": catalogue_binding}
    record(output, value)
    return {"manifest": str(output.resolve()), "sha256": digest(output.read_bytes()), "requests": len(pending)}


if __name__ == "__main__":
    import json
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ("scope", "profile", "catalogue", "store", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(export_requests(args.scope, args.profile, args.catalogue, args.store, args.output)))
