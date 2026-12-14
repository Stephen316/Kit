import sys
from pathlib import Path

from CatalogueReplay import capture_inputs, choose_cases
from FailureRecovery.Fingerprints import SourceFingerprint
from GapRepair.CatalogueBinding import validate_catalogue
from Investigator.Privacy import check_public
from Investigator.Storage import digest, git, record


ROOT = Path(__file__).resolve().parents[3]
SDK = ROOT / "src/convert"
SOLIDWORKS = SDK / "adapters/solidworks"
REFUSALS = (ValueError, TypeError, RuntimeError, NotImplementedError)
PROPERTY_DIAGNOSTIC = "solidworks.part_text_properties_unavailable"
CATCH = SOLIDWORKS / "Core/Properties/WithPartProps.py"
MANAGER = SOLIDWORKS / "Archive/Properties/ReadPropManager.py"
EMPTY = SOLIDWORKS / "Archive/Properties/CheckEmptyProps.py"
GUARDS = {
    (MANAGER, 'raise ValueError("part property manager requires supported archive version")'): "property_archive_version",
    (MANAGER, 'raise ValueError("part properties require an empty compatible native manager")'): "property_root_class_or_tail",
    (MANAGER, "raise EmptyPropOwner(Message)"): "property_qualified_empty_graph",
    (EMPTY, 'raise ValueError("part property manager has an unexpected native owner")'): "property_empty_scope_owner",
    (EMPTY, 'raise ValueError("part property manager policy is outside the empty profile")'): "property_empty_scope_policy",
    (EMPTY, 'raise ValueError("legacy part property manager has nonempty native scopes")'): "property_empty_scope_contents",
}


def exception_frames(error, pinned):
    observations = []
    seen = set()
    while error is not None and id(error) not in seen and len(seen) < 8:
        seen.add(id(error))
        frames = []
        trace = error.__traceback__
        while trace is not None:
            path = Path(trace.tb_frame.f_code.co_filename)
            if path in (CATCH, MANAGER, EMPTY):
                relative = path.relative_to(ROOT).as_posix()
                if relative not in pinned or digest(path.read_bytes()) != pinned[relative]:
                    raise ValueError("diagnostic frame differs from pinned SDK source")
                statement = path.read_text(encoding="utf-8").splitlines()[trace.tb_lineno - 1].strip()
                frames.append({"path": relative, "line": trace.tb_lineno,
                               "function": trace.tb_frame.f_code.co_name,
                               "source_sha256": pinned[relative], "guard": GUARDS.get((path, statement))})
            trace = trace.tb_next
        kind = type(error).__name__
        if frames and kind in {"ValueError", "TypeError", "KeyError", "SyntaxError", "EmptyPropOwner"}:
            observations.append({"exception_type": kind, "frames": frames[-8:]})
        # A suppressed context is still an observed Python exception, but need not be the cause.
        error = error.__cause__ or error.__context__
    return observations


def inspect_archive(content, pinned, *, traced):
    from convert import open_document

    path = Path(sys.modules["convert"].__file__).resolve()
    if not path.is_relative_to(SDK) or path.relative_to(ROOT).as_posix() not in pinned:
        raise ValueError("diagnostic requires the pinned Kit SDK")
    caught = []

    def trace_catch(frame, event, argument):
        if event == "exception" and len(caught) < 8:
            caught.append(exception_frames(argument[1], pinned))
        return trace_catch

    def select_frame(frame, event, _):
        if event == "call" and frame.f_code.co_filename == str(CATCH) and frame.f_code.co_name == "WithPartProps":
            frame.f_trace_lines = False
            return trace_catch
        return None

    def decode():
        return open_document(
            content, source_format="solidworks.sldprt", strict=True,
            include_brep=False, include_tessellation=False,
        )

    before = sys.gettrace()
    if traced and before is not None:
        raise ValueError("diagnostic requires exclusive ownership of the current thread trace")
    try:
        if traced:
            sys.settrace(select_frame)
        document = decode()
    except REFUSALS as error:
        return {"outcome": "refused", "exception_type": type(error).__name__}, []
    finally:
        if traced:
            sys.settrace(before)
    diagnostic_count = sum(item.code == PROPERTY_DIAGNOSTIC for item in document.diagnostics)
    outcome = {"outcome": "parsed", "neutral_sha256": digest(document.to_json(indent=None).encode()),
               "property_diagnostic_count": diagnostic_count}
    return outcome, caught if diagnostic_count == len(caught) == 1 else []


def admitted_case(evidence, store, identity, case, catalogue_sha256, excluded_cases):
    for entry in evidence.catalogues:
        sample = entry["report"]["samples"].get(identity)
        if (entry["identity"] != catalogue_sha256 or entry["plan"].get("mode") != "discovery"
            or entry["store"] != store or not sample or sample.get("native_verified") is not True):
            continue
        selection = entry["plan"]["samples"].get(identity)
        withheld = evidence.planned_holdouts(entry, identity) if selection else set()
        if (withheld and identity not in excluded_cases
            and selection["case"]["recipe"] != "P05" and choose_cases(entry["report"], [identity]) == [case]):
            return sorted(withheld)


def acquire(evidence, gap_id, *, catalogue_sha256, excluded_cases=(), catalogue=None):
    status = evidence.holdouts.independence_status()
    if status["status"] == "independent_evidence_blocked":
        return status
    if gap_id not in evidence.groups:
        raise ValueError("diagnostic requires an admitted failure group")
    _, group, cases, store = evidence.groups[gap_id]
    if catalogue is not None:
        if catalogue["sha256"] != catalogue_sha256 or Path(catalogue["store"]) != store:
            raise ValueError("diagnostic catalogue differs from the requested failure group")
        validate_catalogue(catalogue)
    excluded_cases = frozenset(excluded_cases) | evidence.excluded_cases()
    eligible = []
    for identity, witnesses in sorted(group["cases"].items()):
        withheld = admitted_case(evidence, store, identity, cases[identity], catalogue_sha256, excluded_cases)
        if withheld is None:
            continue
        matching = [row for row in witnesses if any(
            detail["actual"].get("diagnostic", {}).get("code") == PROPERTY_DIAGNOSTIC
            for detail in row["failures"]
        )]
        if matching:
            eligible.append((identity, min(matching, key=lambda row: row["file"]), withheld))
    if not eligible:
        return {"status": "no_guard_observed", "reason": "no_eligible_property_diagnostic_in_discovery"}
    identity, witness, withheld = eligible[0]
    case = cases[identity]
    capture_revision, pins, role, sources, bounds, _, _ = capture_inputs(case, store)
    name = witness["file"]
    if bounds[name]["source_sha256"] != witness["sha256"]:
        raise ValueError("diagnostic archive differs from the failure-group witness")
    revision = git(ROOT, "rev-parse", "HEAD")
    if evidence.reader_revision != revision or git(ROOT, "status", "--porcelain", "--untracked-files=all", "--", "src"):
        raise ValueError("diagnostic reader revision differs from catalogue grouping")
    source = SourceFingerprint(ROOT, "public_decode_document")
    pinned = {entry["path"]: entry["sha256"] for entry in source["files"]}
    control, _ = inspect_archive(sources[name], pinned, traced=False)
    first, first_trace = inspect_archive(sources[name], pinned, traced=True)
    second, second_trace = inspect_archive(sources[name], pinned, traced=True)
    if revision != git(ROOT, "rev-parse", "HEAD") or source != SourceFingerprint(ROOT, "public_decode_document"):
        raise ValueError("diagnostic reader changed during replay")
    if catalogue is not None:
        validate_catalogue(catalogue)
    status = evidence.holdouts.independence_status()
    if status["status"] == "independent_evidence_blocked":
        return status
    if identity in evidence.excluded_cases() or not evidence.holdouts.mark_disclosed({identity}):
        return {"status": "no_guard_observed", "reason": "case_became_withheld_during_replay"}
    repeatable = control == first == second and first_trace == second_trace
    guarded = {(frame["guard"], event["exception_type"], frame["source_sha256"])
               for chain in first_trace for event in chain for frame in event["frames"] if frame["guard"]}
    observations = [{"guard": guard, "exception_type": kind, "source_sha256": pin}
                    for guard, kind, pin in sorted(guarded)] if repeatable else []
    result = {
        "status": "guard_observed" if observations else "no_guard_observed",
        "reader_revision": revision,
        "observations": observations,
        "diagnostic_count": first.get("property_diagnostic_count", 0) if observations else 0,
        "withheld_cases": len(excluded_cases | set(withheld)),
        "confidence": "not found",
        "scope": "strict Kit SDK property diagnostic",
    }
    receipt = {
        "schema": 1, "public": result, "repeatable": repeatable,
        "untraced": control, "traced": [first, second], "frames": first_trace if repeatable else [],
        "reader_source_sha256": source["source_sha256"],
        "capture_revision": capture_revision, "catalogue_sha256": catalogue_sha256,
        "selected_case": identity, "withheld_case": withheld[0], "cohort_withheld_cases": withheld,
        "operator_excluded_cases": sorted(excluded_cases),
        "capture_receipt_sha256": case[1]["receipt"],
        "capture_result_sha256": case[1]["result"],
        "report_sha256": pins["report"]["sha256"], "bundle_sha256": pins[role]["sha256"],
        "input_sha256": bounds[name]["source_sha256"],
    }
    key = digest(receipt)
    semantic = digest({"observations": observations, "diagnostic_count": result["diagnostic_count"],
                       "input_sha256": receipt["input_sha256"], "reader_source_sha256": source["source_sha256"]})
    check_public(result)
    record(evidence.directory / "Findings" / (key + ".json"), receipt)
    return {**result, "evidence_id": key, "semantic_evidence_sha256": semantic}
