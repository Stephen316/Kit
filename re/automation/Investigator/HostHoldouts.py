from collections import defaultdict
from contextlib import contextmanager
from hashlib import file_digest
import os
from pathlib import Path
from time import sleep

from Investigator.Storage import digest, read, record
from Investigator.HostHistory import CASE, PIN, historical_cases, historical_investigations, historical_requests
from Investigator.CaptureHistory import HANDLE, claims_in, cross_scope_witnesses, owned_controls, owned_state, recover_owned
from InferenceInputs import parse_metadata, read_file
from Records import digest as case_digest
from Supervisor import Busy, lock


def cohorts_for(samples):
    projected = defaultdict(dict)
    identities = set()
    features = {}
    for identity, feature, case in samples:
        identities.add(identity)
        features[identity] = feature
        parameters = case.get("parameters", {})
        options = {key: value for key, value in case.get("options", {}).items() if key != "program"}
        fixed_case = {key: value for key, value in case.items() if key not in {"parameters", "options"}}
        for quantity in sorted(parameters) or [None]:
            fixed = {name: value for name, value in parameters.items() if name != quantity}
            key = digest([feature, fixed_case, options, quantity, fixed])
            projected[(key, feature, quantity)][identity] = (
                digest(parameters[quantity]) if quantity is not None else None
            )
    assigned = set()
    assignments = {}
    for (key, feature, quantity), members in projected.items():
        if len(set(members.values())) < 2:
            continue
        assigned.update(members)
        assignments[key] = {"feature": feature, "quantity": quantity, "cases": sorted(members)}
    for identity in sorted(identities - assigned):
        key = digest(["unpaired", identity])
        assignments[key] = {"feature": features[identity], "quantity": None, "cases": [identity]}
    return assignments


class HostHoldouts:
    def __init__(self, directory):
        self.directory = Path(directory) / "HostHoldouts"
        self.plans = {}
        self.cases = set()
        self.protected = set()
        self.uncertain = set()
        self.cross_scope_validation = None

    def recover_history(self, catalogues, intake=None, *, investigator_sources=None,
                        investigator_configurations=None):
        rosters = {identity: {case for case, sample in report["samples"].items()
                              if sample.get("native_verified") is True}
                   for identity, report in catalogues if report is not None}
        with self.ownership():
            self.uncertain.clear()
            self.plans.clear()
            for pin, request, group, group_pin in historical_requests(self.directory.parent, intake):
                custody = self.directory / "ExposureHistoryV2" / (pin + ".json")
                if custody.exists():
                    continue
                catalogue = request["catalogue_sha256"]
                cases = historical_cases(request, group, group_pin)
                basis = "original_rule_group"
                if cases is None:
                    cases = rosters.get(catalogue)
                    basis = "entire_authenticated_catalogue"
                if cases is None:
                    self.uncertain.add(catalogue)
                    self.marker(self.directory / "ExposureHistoryUnresolved" / (pin + ".json"),
                                {"schema": 1, "request_sha256": pin, "catalogue_sha256": catalogue,
                                 "reason": "original_case_roster_unavailable"})
                    continue
                for identity in sorted(cases):
                    self.marker(self.path("Historical", identity), {"schema": 1, "case": identity})
                record(custody, {"schema": 1, "request_sha256": pin, "catalogue_sha256": catalogue,
                                 "basis": basis, "cases": sorted(cases)})
            self.recover_investigators(investigator_sources or {}, investigator_configurations or {})

    def recover_investigators(self, sources, configurations):
        for scope, configuration in configurations.items():
            if scope == digest(configuration):
                self.marker(self.directory / "CrossScopeSources" / (scope + ".json"), configuration)
        admitted = self.cross_scope_sources()
        scope_settings = {**admitted, **configurations}
        exposures = list(historical_investigations(self.directory.parent))
        capture_claims = defaultdict(set)
        capture_controls = {}
        recovered = {}
        for scope, _, _, context, _ in exposures:
            for handle, capture_pin, controls in claims_in(context):
                if capture_pin is not None:
                    capture_claims[scope, handle].add(capture_pin)
                if controls is not None:
                    capture_controls[scope, handle] = controls
        witnesses = list(historical_investigations(self.directory.parent, include_tracked=True)) if admitted else []
        cross_scope = cross_scope_witnesses(witnesses, admitted, recovered)
        for scope, pin, reason, context, _ in exposures:
            bindings = list(sources.get(scope, ()))
            unresolved_captures = set()
            unbounded_captures = set()
            invalid_cross_attributions = set()
            direct_checks = {}
            attributions = {}
            claims = list(claims_in(context))
            for handle, claimed_pin, controls in claims:
                verified = False
                pins = {claimed_pin} if claimed_pin is not None else capture_claims[scope, handle]
                for capture_pin in pins:
                    key = (scope, handle, capture_pin)
                    if key not in recovered:
                        recovered[key] = recover_owned(scope_settings.get(scope), handle, capture_pin)
                    bindings.append((capture_pin, recovered[key]))
                    verified |= recovered[key] is not None
                attribution = "authenticated_capture_roster"
                if not verified:
                    unresolved_captures.add(handle)
                    attribution = "handle_bound_controls"
                    if controls is None:
                        controls = capture_controls.get((scope, handle)) or owned_controls(scope_settings.get(scope), handle)
                resolution = self.path("UnattributedExposure/Resolved", [scope, pin, handle])
                prior_cross = (resolution.is_file()
                               and read(resolution)["basis"] == "authenticated_cross_scope_control_pattern")
                cross = cross_scope.get(handle)
                new_cross = controls is None and not pins and scope not in admitted
                direct = self.direct_cross_scope_binding(scope, admitted[scope], handle) if prior_cross and scope in admitted else None
                if prior_cross:
                    direct_checks[handle] = direct
                refresh = (direct is not None and cross is not None and (verified or not pins)
                           and direct["controls_sha256"] == cross[1]["controls_sha256"]
                           and direct["report_sha256"] == cross[1]["source_report_sha256"]
                           and (controls is None or direct["controls_sha256"] == digest(controls)))
                if cross is not None and (new_cross or refresh):
                    controls, witness = cross
                    attribution = "authenticated_cross_scope_control_pattern"
                    audit = {"schema": 1, "scope_sha256": scope, "request_sha256": pin,
                             "capture": handle, "basis": attribution, **witness}
                    if refresh:
                        audit["direct_binding"] = direct
                    opened = self.path("UnattributedExposure/Open", [scope, pin, handle])
                    self.marker(opened, {"schema": 1, "scope_sha256": scope,
                                         "request_sha256": pin, "capture": handle})
                    self.marker(self.path("CrossScopeAttribution", audit), audit)
                elif prior_cross:
                    invalid_cross_attributions.add(handle)
                if not verified:
                    if controls is not None:
                        marker = self.directory / "CaptureExposurePatterns" / (digest(controls) + ".json")
                        self.marker(marker, {"schema": 1, "controls": controls})
                    else:
                        unbounded_captures.add(handle)
                        continue
                attributions[handle] = attribution
            catalogues = sorted({identity for identity, _ in bindings})
            unresolved = {identity for identity, report in bindings if report is None}
            unresolved -= {identity for identity, report in bindings if report is not None}
            if unbounded_captures:
                unresolved.update(catalogues)
            scope_marker = None
            if not claims:
                scope_marker = self.path("UnattributedScopeExposure/Open", [scope, pin])
                self.marker(scope_marker, {"schema": 1, "scope_sha256": scope, "request_sha256": pin,
                                          "reason": "legacy_input_has_no_authenticated_scope_roster"})
            custody = self.directory / "InvestigatorExposureV2" / (digest([scope, pin, catalogues, sorted(unresolved),
                                                                          sorted(unresolved_captures), sorted(unbounded_captures),
                                                                          reason]) + ".json")
            cases = {identity for _, report in bindings if report is not None
                     for identity, row in report["samples"].items() if row.get("native_verified") is True}
            self.uncertain.update(unresolved)
            for identity in sorted(cases):
                self.marker(self.path("Historical", identity), {"schema": 1, "case": identity})
            for handle in unbounded_captures | invalid_cross_attributions:
                marker = self.path("UnattributedExposure/Open", [scope, pin, handle])
                self.marker(marker, {"schema": 1, "scope_sha256": scope, "request_sha256": pin, "capture": handle})
                previous = self.path("UnattributedExposure/Resolved", [scope, pin, handle])
                if previous.is_file() and read(previous)["basis"] == "authenticated_cross_scope_control_pattern":
                    direct = direct_checks.get(handle)
                    cross = cross_scope.get(handle)
                    revoked = {"schema": 1, "scope_sha256": scope, "request_sha256": pin, "capture": handle,
                               "reason": "authenticated_cross_scope_witnesses_no_longer_agree",
                               "direct_custody_sha256": digest(direct) if direct is not None else None,
                               "witness_set_sha256": cross[1]["witness_set_sha256"] if cross is not None else None,
                               "observed_inputs_sha256": digest(sorted((source, request, input_pin or "")
                                                                        for source, request, _, _, input_pin in witnesses
                                                                        if source in admitted)),
                               "prior_resolved_sha256": digest(previous.read_bytes())}
                    self.marker(self.path("CrossScopeRevocations", revoked), revoked)
            for handle, basis in attributions.items():
                if handle in unbounded_captures:
                    continue
                marker = self.path("UnattributedExposure/Resolved", [scope, pin, handle])
                if not marker.exists():
                    self.marker(marker, {"schema": 1, "scope_sha256": scope, "request_sha256": pin,
                                         "capture": handle, "basis": basis})
            self.marker(custody, {"schema": 1, "scope_sha256": scope, "request_sha256": pin,
                             "catalogues": catalogues, "cases": sorted(cases),
                             "unresolved_catalogues": sorted(unresolved),
                             "unresolved_captures": sorted(unresolved_captures),
                             "unbounded_captures": sorted(unbounded_captures),
                             "reason": "historical_scope_has_no_bound_catalogue" if not catalogues else reason})
            if scope_marker is not None and bindings and not unresolved:
                self.marker(scope_marker.parents[1] / "ResolvedV2" / scope_marker.name,
                            {"schema": 2, "scope_sha256": scope, "request_sha256": pin,
                             "catalogues": catalogues, "basis": "authenticated_scope_catalogues",
                             "custody": custody.stem, "custody_sha256": digest(custody.read_bytes())})
        self.cross_scope_validation = None

    def cross_scope_sources(self):
        settings = {}
        for path in (self.directory / "CrossScopeSources").glob("*.json"):
            configuration = read(path)
            if digest(configuration) != path.stem:
                raise ValueError("cross-scope capture authority changed")
            settings[path.stem] = configuration
        return settings

    def direct_cross_scope_binding(self, scope, configuration, handle):
        try:
            owner = Path(configuration["directory"]).resolve(strict=True)
            state = owner / "Native" / handle.removeprefix("capture-") / "State.json"
            if state.resolve(strict=True) != state:
                return None
            state_pin = digest(state.read_bytes())
            output, controls = owned_state(configuration, handle)
            report, plan = output / "CatalogueResult.json", output / "AuthoringPlan.json"
            if any(path.resolve(strict=True) != path for path in (report, plan)):
                return None
            report_bytes, plan_bytes = report.read_bytes(), plan.read_bytes()
            authored = parse_metadata(plan_bytes)
            if (authored["source_revision"] != configuration["native_revision"]
                or authored["inputs_sha256"] != parse_metadata(report_bytes)["plan_sha256"]
                or digest(state.read_bytes()) != state_pin):
                return None
            return {"scope_sha256": scope, "state_sha256": state_pin, "controls_sha256": digest(controls),
                    "report_sha256": digest(report_bytes), "plan_sha256": digest(plan_bytes)}
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def current_cross_scope(self, handles):
        admitted = self.cross_scope_sources()
        sources = self.directory.parent / "Investigator"
        files = set()
        for scope, configuration in admitted.items():
            for path in (sources / scope).glob("Decision*/Request.json"):
                files.update([path, path.with_name("Input.json")])
            owner = Path(configuration["directory"])
            for handle in handles:
                if not HANDLE.fullmatch(handle):
                    raise ValueError("invalid historical capture handle")
                folder = owner / "Native" / handle.removeprefix("capture-")
                files.update([folder / "State.json", folder / "Capture/AuthoringPlan.json",
                              folder / "Capture/CatalogueResult.json"])
                files.update(path for path in (folder / "Capture/Store/objects").rglob("*") if path.is_file())
        changes = []
        for path in sorted(files):
            try:
                with path.open("rb") as source:
                    changes.append((str(path), file_digest(source, "sha256").hexdigest()))
            except FileNotFoundError:
                changes.append((str(path), None))
        pin = digest([sorted(handles), sorted(admitted), changes])
        if self.cross_scope_validation is None or self.cross_scope_validation[0] != pin:
            exposures = historical_investigations(sources.parent, include_tracked=True)
            current = cross_scope_witnesses(exposures, admitted, {}, handles)
            self.cross_scope_validation = pin, current
        return self.cross_scope_validation[1]

    def independence_status(self):
        state = self.directory / "UnattributedExposure"
        count = 0
        cross = {}
        for marker in (state / "Open").glob("*.json"):
            resolved = state / "Resolved" / marker.name
            if not resolved.is_file():
                count += 1
                continue
            row = read(resolved)
            if row["basis"] == "authenticated_cross_scope_control_pattern":
                cross[(row["scope_sha256"], row["request_sha256"], row["capture"])] = row["capture"]
        if cross:
            current = self.current_cross_scope(set(cross.values()))
            admitted = self.cross_scope_sources()
            direct_bindings = {}
            revocations = set()
            for path in (self.directory / "CrossScopeRevocations").glob("*.json"):
                revoked = read(path)
                revocations.add((revoked["scope_sha256"], revoked["request_sha256"], revoked["capture"],
                                 revoked.get("direct_custody_sha256"), revoked.get("witness_set_sha256")))
            accepted = set()
            for path in (self.directory / "CrossScopeAttribution").glob("*.json"):
                audit = read(path)
                key = (audit["scope_sha256"], audit["request_sha256"], audit["capture"])
                if key not in cross or audit["capture"] not in current:
                    continue
                _, witness = current[audit["capture"]]
                if not all(audit.get(field) == value for field, value in witness.items()):
                    continue
                scope, _, handle = key
                direct = None
                if scope in admitted:
                    if (scope, handle) not in direct_bindings:
                        direct_bindings[scope, handle] = self.direct_cross_scope_binding(scope, admitted[scope], handle)
                    direct = direct_bindings[scope, handle]
                    if direct is None or audit.get("direct_binding") != direct:
                        continue
                current_revocation = (*key, digest(direct) if direct is not None else None, witness["witness_set_sha256"])
                if current_revocation not in revocations:
                    accepted.add(key)
            count += len(set(cross) - accepted)
        if count:
            return {"status": "independent_evidence_blocked", "reason": "historical_capture_exposure_unattributed",
                    "unresolved_captures": count}
        scopes = self.directory / "UnattributedScopeExposure"
        count = sum(not self.scope_exposure_resolved(marker)
                    for marker in (scopes / "Open").glob("*.json"))
        if count:
            return {"status": "independent_evidence_blocked", "reason": "historical_scope_exposure_unattributed",
                    "unresolved_scopes": count}
        return {"status": "independent_evidence_eligible"}

    def scope_exposure_resolved(self, marker):
        try:
            opened = read(marker)
            resolved = read(marker.parents[1] / "ResolvedV2" / marker.name)
            if (resolved["schema"] != 2 or resolved["basis"] != "authenticated_scope_catalogues"
                    or any(resolved[key] != opened[key] for key in ("scope_sha256", "request_sha256"))
                    or marker.stem != digest([opened["scope_sha256"], opened["request_sha256"]])
                    or not PIN.fullmatch(resolved["custody"])):
                return False
            path = self.directory / "InvestigatorExposureV2" / (resolved["custody"] + ".json")
            raw = read_file(path, 16 * 1024 * 1024)
            custody = parse_metadata(raw)
            if (digest(raw) != resolved["custody_sha256"] or custody["schema"] != 1
                    or any(resolved[key] != custody[key] for key in ("scope_sha256", "request_sha256", "catalogues"))
                    or not custody["catalogues"] or not all(PIN.fullmatch(pin) for pin in custody["catalogues"])
                    or any(custody[key] != [] for key in
                           ("unresolved_catalogues", "unresolved_captures", "unbounded_captures"))):
                return False
            return isinstance(custody["cases"], list) and all(CASE.fullmatch(case) and
                       read(self.path("Historical", case)) == {"schema": 1, "case": case}
                       for case in custody["cases"])
        except (OSError, ValueError, TypeError, KeyError):
            return False

    def historical(self, identity):
        return self.path("Historical", identity).exists()

    def heldout_eligible(self, identity):
        return (self.path("Cases", identity).is_file()
                and not self.historical(identity) and not self.path("Disclosed", identity).exists())

    @contextmanager
    def ownership(self):
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        while True:
            try:
                descriptor = lock(self.directory / "Admission.lock")
                break
            except Busy:
                sleep(0.05)
        try:
            yield
        finally:
            os.close(descriptor)

    def path(self, kind, identity):
        return self.directory / kind / (digest(identity) + ".json")

    def marker(self, path, value):
        if path.exists():
            if read(path) != value:
                raise ValueError("stored host evidence custody changed")
        else:
            record(path, value)

    def write_disclosures(self, identities):
        safe = {identity for identity in identities if not self.path("Cases", identity).exists()}
        for identity in sorted(safe):
            self.marker(self.path("Disclosed", identity), {"schema": 1, "case": identity})
        return safe

    def mark_disclosed(self, identities):
        with self.ownership():
            return self.write_disclosures(set(identities) - self.protected)

    def import_legacy(self, pin, cases):
        prior = self.directory / "Plans" / (pin + ".json")
        if prior.exists():
            self.write_disclosures(cases)
        migration = self.directory / "LegacyV2Imported.json"
        if not migration.exists():
            for path in sorted((self.directory / "PlansV2").glob("*.json")):
                previous = read(path)
                for cohort in previous["assignments"].values():
                    self.write_disclosures(cohort["cases"])
            self.marker(migration, {"schema": 1})

    def admit(self, plan, catalogue_sha256=None):
        pin = digest(plan)
        scope_blocked = self.independence_status()["status"] == "independent_evidence_blocked"
        scope = (pin, catalogue_sha256, scope_blocked)
        if scope in self.plans and all(row["withheld_case"] is None or self.heldout_eligible(row["withheld_case"])
                                       for row in self.plans[scope].values()):
            return self.plans[scope]
        discovery = []
        blocked = set()
        roster = set()
        for identity, selection in plan["samples"].items():
            case = {key: value for key, value in selection["case"].items() if key != "id"}
            if identity != "solidworks:" + case_digest(case)[:16]:
                continue
            roster.add(identity)
            if case["recipe"] == "P05" or plan.get("mode") not in (None, "discovery"):
                blocked.add(identity)
            else:
                discovery.append((identity, selection["feature"], case))
        assignments = cohorts_for(discovery)
        with self.ownership():
            self.import_legacy(pin, roster)
            for marker in (self.directory / "CaptureExposurePatterns").glob("*.json"):
                feature, quantity, values, _ = read(marker)["controls"]
                for identity, selected_feature, case in discovery:
                    if selected_feature == feature and case.get("parameters", {}).get(quantity) in values:
                        self.marker(self.path("Historical", identity), {"schema": 1, "case": identity})
            historical = {identity for identity in roster if self.historical(identity)}
            unknown = catalogue_sha256 in self.uncertain
            scope_blocked = self.independence_status()["status"] == "independent_evidence_blocked"
            scope = (pin, catalogue_sha256, scope_blocked)
            admission = digest([pin, sorted(historical), unknown, scope_blocked])
            path = self.directory / "PlansV4" / (admission + ".json")
            if path.exists():
                planned = read(path)
                if (planned["schema"] != 4 or planned["plan_sha256"] != pin
                    or {key: {k: v for k, v in row.items() if k != "withheld_case"}
                        for key, row in planned["assignments"].items()} != assignments):
                    raise ValueError("stored full-plan host holdouts changed")
            else:
                quarantined = roster.copy() if unknown else set(blocked)
                for key, row in sorted(assignments.items()):
                    candidates = [identity for identity in row["cases"]
                                  if not unknown and not scope_blocked and identity not in historical
                                  and not self.path("Disclosed", identity).exists()]
                    if not candidates:
                        if not scope_blocked or unknown:
                            quarantined.update(row["cases"])
                        row["withheld_case"] = None
                        continue
                    previous = [identity for identity in candidates if self.path("Cohorts/" + key, identity).exists()]
                    protected = [identity for identity in candidates if self.path("Cases", identity).exists()]
                    withheld = max(previous or protected or candidates)
                    row["withheld_case"] = withheld
                    self.marker(self.path("Cases", withheld), {"schema": 1, "case": withheld})
                    self.marker(self.path("Cohorts/" + key, withheld), {"schema": 1, "case": withheld})
                for identity in sorted(blocked):
                    if identity not in historical and not self.path("Disclosed", identity).exists():
                        self.marker(self.path("Cases", identity), {"schema": 1, "case": identity})
                planned = {"schema": 4, "plan_sha256": pin, "assignments": assignments,
                           "historical_exposure_unresolved": unknown,
                           "blocked_cases": sorted(quarantined)}
                record(path, planned)
        self.cases.update(roster)
        self.protected.update(planned["blocked_cases"])
        self.plans[scope] = planned["assignments"]
        return self.plans[scope]

    def counterparts(self, plan, identity, quantity=None, *, catalogue_sha256=None):
        return {row["withheld_case"] for row in self.admit(plan, catalogue_sha256).values()
                if row["withheld_case"] is not None and identity in row["cases"]
                and self.heldout_eligible(row["withheld_case"])
                and (quantity is None or row["quantity"] == quantity)}

    def excluded(self):
        return self.protected | {identity for identity in self.cases
                                 if (self.directory / "Cases" / (digest(identity) + ".json")).is_file()}
