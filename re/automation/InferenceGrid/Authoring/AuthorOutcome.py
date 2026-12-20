# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from json import loads

from Ledger import Ledger
from InferenceGrid.Authoring.NativeProofs import ReadNativeProof


# native capture completion and unresolved decoding must remain separate observable outcomes
def AuthorOutcome(Directory, PlanValue, Submissions, Failures):
    from InferenceGrid.Authoring.EditContrasts import DiscoveryRows, PlanContrasts
    from InferenceGrid.Authoring.AssemblyStateDiscovery import Cross
    states=[]
    comparisons = []
    Samples = {}
    with Ledger(Directory / "Store") as StateValue:
        NativeVerified, NativeRejected = ReadNativeProof(StateValue, PlanValue, Submissions)
        for Submission in Submissions:
            JobsValue = [
                StateValue.status(JobId)["jobs"][0]
                for JobId in [*Submission["capture"], Submission["decode"]]
            ]
            StatesValue = {JobValue["state"] for JobValue in JobsValue}
            if StatesValue == {"completed"}:
                pin = JobsValue[-1]["result"]
                raw = StateValue.objects.path(pin).read_bytes()
                if sha256(raw).hexdigest() != pin:
                    raise ValueError("catalogue decoder result differs from controller pin")
                ResultValue = loads(raw)
                comparisons.extend(DiscoveryRows(PlanValue, NativeVerified, Submission, JobsValue,
                                                 ResultValue["result"]["records"]))
                state=ResultValue["result"]["records"].get("assembly_state")
                if state and len(Submission["samples"])==1:
                    identity=Submission["samples"][0]
                    if identity in NativeVerified and PlanValue["samples"][identity]["case"]["recipe"]=="assembly-component-state":
                        states.append(state)
                StatusValue = ResultValue["result"]["records"]["status"]
            elif StatesValue & {"failed", "rejected"}:
                StatusValue = "failed"
            else:
                StatusValue = next(
                    (
                        NameValue
                        for NameValue in (
                            "running",
                            "waiting_application",
                            "waiting_evidence",
                            "queued",
                        )
                        if NameValue in StatesValue
                    ),
                    "unfinished",
                )
            for Identity in Submission["samples"]:
                Reason = NativeRejected.get(Identity)
                Samples[Identity] = {
                    "status": "failed" if Reason is not None else StatusValue,
                    "native_verified": Identity in NativeVerified,
                    "jobs": JobsValue,
                }
                if Reason is not None:
                    Samples[Identity]["native_rejection"] = Reason
    CountsValue = {}
    for Application, FeaturesValue in PlanValue["features"].items():
        CountsValue[Application] = {}
        for EntryValue in FeaturesValue.values():
            StatusValue = EntryValue["status"]
            if StatusValue == "planned":
                SampleStates = {
                    Samples[Identity]["status"] for Identity in EntryValue["samples"]
                }
                StatusValue = (
                    "read"
                    if SampleStates == {"read"}
                    else sorted(SampleStates - {"read"})[0]
                )
            CountsValue[Application][StatusValue] = (
                CountsValue[Application].get(StatusValue, 0) + 1
            )
    Failed = bool(Failures) or any(
        Value["status"] == "failed" for Value in Samples.values()
    )
    ControlsRead = all(
        Samples.get(Identity, {}).get("status") == "read"
        for Features in PlanValue["features"].values()
        for Entry in Features.values()
        for Identity in Entry.get("control_samples", [])
    )
    Complete = ControlsRead and not PlanValue.get("document_demonstrators") and all(
        set(CountValue) <= {"read", "not_selected"}
        for CountValue in CountsValue.values()
    )
    return {
        "schema_version": 1,
        "status": (
            "failed" if Failed else "completed" if Complete else "coverage_incomplete"
        ),
        "plan_sha256": PlanValue["inputs_sha256"],
        "features": CountsValue,
        **({"edit_contrasts": list(PlanContrasts(comparisons))} if comparisons else {}),
        "samples": Samples,
        **({"assembly_state":Cross(states)} if states else {}),
        "supervisor_failures": Failures,
        "native_verified_samples": len(NativeVerified),
        "portable_complete": False,
    }
