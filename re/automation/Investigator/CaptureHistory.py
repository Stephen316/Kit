import re
from collections import defaultdict
from pathlib import Path

from Investigator.Storage import digest, read
from Records import digest as record_digest


HANDLE = re.compile(r"capture-[0-9a-f]{16}")
PIN = re.compile(r"[0-9a-f]{64}")


def claims_in(value, *, invalid_controls=None):
    if isinstance(value, dict):
        handle, pin = value.get("capture_id"), value.get("capture_receipt")
        if isinstance(handle, str) and HANDLE.fullmatch(handle):
            controls = None
            keys = ("feature", "quantity", "values", "mode")
            if all(key in value for key in keys) and isinstance(value["values"], list):
                proposed = [value[key] for key in keys]
                if "capture-" + digest(proposed)[:16] == handle:
                    controls = proposed
                elif invalid_controls is not None:
                    invalid_controls.add(handle)
            yield handle, pin if isinstance(pin, str) and PIN.fullmatch(pin) else None, controls
        for child in value.values():
            yield from claims_in(child, invalid_controls=invalid_controls)
    elif isinstance(value, list):
        for child in value:
            yield from claims_in(child, invalid_controls=invalid_controls)


def cross_scope_witnesses(exposures, configurations, recovered, handles=None):
    claims = defaultdict(set)
    evidence = defaultdict(set)
    verified = defaultdict(list)
    invalid = set()
    for scope, request_pin, _, context, input_pin in exposures:
        if scope not in configurations or input_pin is None:
            continue
        configuration = configurations[scope]
        for handle, report_pin, controls in claims_in(context, invalid_controls=invalid):
            if handles is not None and handle not in handles:
                continue
            if report_pin is not None or controls is not None:
                evidence[handle].add((scope, request_pin, input_pin, report_pin or "", digest(controls) if controls else ""))
            if controls is not None:
                claims[handle].add(digest(controls))
            if report_pin is None:
                continue
            key = (scope, handle, report_pin)
            if key not in recovered:
                recovered[key] = recover_owned(configuration, handle, report_pin)
            if recovered[key] is None or not any(row["native_verified"] is True for row in recovered[key]["samples"].values()):
                invalid.add(handle)
                continue
            try:
                output, controls = owned_state(configuration, handle)
            except (OSError, ValueError, TypeError, KeyError):
                invalid.add(handle)
                continue
            seal = digest(controls)
            claims[handle].add(seal)
            owner = (output, configuration["native_revision"], report_pin)
            witness = {"source_scope_sha256": scope, "source_request_sha256": request_pin,
                       "source_input_sha256": input_pin, "source_report_sha256": report_pin,
                       "controls_sha256": seal}
            verified[handle].append((owner, controls, witness))
    result = {}
    for handle, witnesses in verified.items():
        if (handle in invalid or len(claims[handle]) != 1
            or len({owner for owner, _, _ in witnesses}) != 1):
            continue
        _, controls, witness = min(witnesses, key=lambda row: (row[2]["source_scope_sha256"], row[2]["source_request_sha256"]))
        result[handle] = controls, {**witness, "witness_set_sha256": digest(sorted(evidence[handle]))}
    return result


def owned_state(configuration, handle):
    if configuration is None or not HANDLE.fullmatch(handle):
        raise ValueError("the historical capture scope is unavailable")
    owner = Path(configuration["directory"]).resolve(strict=True)
    folder = owner / "Native" / handle.removeprefix("capture-")
    output = folder / "Capture"
    state = read(folder / "State.json")
    controls = [state[key] for key in ("feature", "quantity", "values", "mode")]
    if (folder.resolve(strict=True) != folder or state["handle"] != handle
        or "capture-" + digest(controls)[:16] != handle or Path(state["output"]) != output):
        raise ValueError("the historical capture state does not bind the requested handle")
    return output, controls


def owned_controls(configuration, handle):
    try:
        return owned_state(configuration, handle)[1]
    except (OSError, ValueError, TypeError, KeyError):
        return None


def ordered_selections(plan, controls):
    feature, quantity, values, _ = controls
    by_value = {}
    if plan.get("parameter_grid", "baseline") != "baseline":
        raise ValueError("owned capture must use the baseline authoring grid")
    for identity, selection in plan["samples"].items():
        case = selection["case"]
        definition = {key: value for key, value in case.items() if key != "id"}
        case_id = record_digest(definition)[:16]
        value = definition["parameters"][quantity]
        if (identity != "solidworks:" + case_id or case["id"] != case_id
            or selection["application"] != "solidworks" or selection["feature"] != feature or value in by_value):
            raise ValueError("owned capture plan differs from its targeted controls")
        by_value[value] = selection
    if len(by_value) != len(values) or set(by_value) != set(values):
        raise ValueError("owned capture plan changed the targeted control roster")
    return [by_value[value] for value in values]


def recover_owned(configuration, handle, pin):
    from CatalogueReplay import capture_inputs, choose_cases

    try:
        output, controls = owned_state(configuration, handle)
        if output.resolve(strict=True) != output:
            return None
        result = output / "CatalogueResult.json"
        if digest(result.read_bytes()) != pin:
            return None
        report, plan = read(result), read(output / "AuthoringPlan.json")
        selected = ordered_selections(plan, controls)
        if (plan["source_revision"] != configuration["native_revision"] or plan["mode"] != controls[-1]
            or report["plan_sha256"] != plan["inputs_sha256"]
            or report["plan_sha256"] != record_digest([plan["source_revision"], plan["mode"], selected])):
            return None
        identities = {identity for identity, entry in report["samples"].items() if entry["native_verified"] is True}
        for case in choose_cases(report, sorted(identities)) if identities else ():
            if case[0] not in plan["samples"]:
                return None
            capture_inputs(case, output / "Store")
        if digest(result.read_bytes()) != pin:
            return None
        return report
    except (OSError, ValueError, TypeError, KeyError):
        return None
