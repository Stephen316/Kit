from pathlib import Path
import re

from Investigator.Storage import digest, read


CASE = re.compile(r"solidworks:[0-9a-f]{16}")
PIN = re.compile(r"[0-9a-f]{64}")
EVIDENCE_KEYS = {"failures", "examples", "discovery_values", "hypotheses", "values", "capture_receipt", "capture_id"}


def historical_requests(shared, intake):
    pinned_groups = {row["request_sha256"]: row for row in (intake or {}).get("pending", [])
                     if "supplement" not in row}
    trusted = {Path(row["request"]): row["request_sha256"] for row in (intake or {}).get("reservations", [])}
    paths = {*trusted, *shared.glob("*/*/Request.json"), *shared.glob("*/*/Retry-*/Request.json")}
    seen = set()
    for path in sorted(paths, key=lambda source: (source not in trusted, str(source))):
        request = read(path)
        catalogue = request.get("catalogue_sha256", "")
        if not isinstance(catalogue, str) or not PIN.fullmatch(catalogue) or not isinstance(request.get("rule"), str):
            continue
        if request.get("host_disclosure_schema") == 1 or "failures" not in request.get("finding", {}):
            continue
        request_pin = digest(path.read_bytes())
        if path in trusted and trusted[path] != request_pin:
            raise ValueError("historical repair reservation changed")
        if request_pin in seen:
            continue
        seen.add(request_pin)
        group_pin = pinned_groups.get(request_pin)
        if group_pin is not None:
            yield request_pin, request, Path(group_pin["group"]), group_pin["group_sha256"]
            continue
        yield request_pin, request, None, None


def historical_cases(request, path, pin):
    if path is None or pin is None or not path.is_file():
        return None
    try:
        group = read(path)
        if digest(path.read_bytes()) != pin:
            return None
        cases = group["cases"]
        if (digest(group["rule"]) != request["rule"] or not isinstance(cases, dict)
            or not cases or not all(CASE.fullmatch(case) for case in cases)
            or len(cases) < request["finding"].get("cases", 1)):
            return None
        return set(cases)
    except (OSError, ValueError, TypeError, KeyError):
        return None


def has_exposure(value):
    if isinstance(value, dict):
        return any((key in EVIDENCE_KEYS and bool(child)) or has_exposure(child) for key, child in value.items())
    return isinstance(value, list) and any(map(has_exposure, value))


def historical_investigations(shared, *, include_tracked=False):
    for path in sorted((shared / "Investigator").glob("*/Decision*/Request.json")):
        scope = path.parent.parent.name
        if not PIN.fullmatch(scope):
            continue
        request = read(path)
        if not include_tracked and request.get("host_disclosure_schema") == 1:
            continue
        input_path = path.with_name("Input.json")
        input_pin = request.get("input_sha256")
        if not input_path.is_file() and input_pin is None:
            continue
        request_pin = digest(path.read_bytes())
        try:
            if digest(input_path.read_bytes()) != input_pin:
                yield scope, request_pin, "provider_input_provenance_unavailable", {}, None
                continue
            context = read(input_path)["context"]
            if not isinstance(context, dict) or has_exposure(context):
                yield scope, request_pin, "prior_provider_input_contains_evidence", context, input_pin
        except (OSError, ValueError, TypeError, KeyError):
            yield scope, request_pin, "provider_input_provenance_unavailable", {}, None


def admitted_rosters(descriptors):
    from GapRepair.CatalogueBinding import validate_catalogue

    rosters = {}
    for descriptor in descriptors:
        identity = descriptor["sha256"]
        if not PIN.fullmatch(identity) or identity in rosters:
            continue
        try:
            rosters[identity] = validate_catalogue(descriptor)[0]
        except (OSError, ValueError, TypeError, KeyError):
            rosters[identity] = None
    return list(rosters.items())


def historical_intake_catalogue(binding):
    if binding is None:
        return []
    try:
        path = Path(binding["manifest"])
        if digest(path.read_bytes()) == binding["sha256"]:
            return [read(path)["catalogue"]]
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return []
