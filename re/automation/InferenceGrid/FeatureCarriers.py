# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from pathlib import Path
import subprocess

from InferenceGrid.FeatureAssessment import ProvisionAssessment, ReadFeatureAssessment
from Ledger import Ledger
from NativeLayoutInference import AUTHORITIES, KIND, SCOPE
from Records import canonical, digest, specification

ROOT = Path(__file__).resolve().parents[3]
CORPUS = "re/solidworks/SavedEdit20261207"


def CarrierSchedule(revision):
    def tracked(path):
        return subprocess.check_output(["git", "-C", str(ROOT), "cat-file", "blob", revision + ":" + path], timeout=30)
    import hashlib
    import json
    manifest = json.loads(tracked(CORPUS + "/Manifest.json"))
    (case,) = [item for item in manifest["cases"] if item["phase"] == "discovery"]
    source = tracked(CORPUS + "/" + case["file"])
    if hashlib.sha256(source).hexdigest() != case["sha256"]:
        raise ValueError("carrier discovery file differs from its native capture pin")
    plan = canonical({"scope": SCOPE, "source_sha256": case["sha256"], "capture_revision": manifest["capture_revision"]}).encode()
    bindings = {"carrier:plan": plan, "carrier:source": source}
    for role, folder in (("trim", "TrimmedCarrier"), ("owner", "ActiveOwner")):
        raw = tracked("re/solidworks/measurements/2026/" + folder + "/LoaderDescriptor.json")
        if hashlib.sha256(raw).hexdigest() != AUTHORITIES[role][1]:
            raise ValueError("carrier loader descriptor differs from the traced authority")
        bindings["carrier:" + role] = raw
    job = specification({"id": "inference:" + digest(SCOPE), "kind": KIND,
                         "rule_version": "traced-carrier-dispatch@1", "tool_version": revision,
                         "inputs": {name: "carrier:" + name for name in ("plan", "source", *AUTHORITIES)},
                         "depends_on": [], "options": {"scope": SCOPE}})
    return bindings, {"schedule_version": 1, "jobs": [job], "priority": [{"id": job["id"], "family": "saved-prism", "documents": [case["sha256"]], "distinguishing_evidence": ["independent-save", "trimmed-carrier", "loader-descriptor"]}]}


def SubmitCarriers(store, revision, Dependencies=()):
    return ProvisionAssessment(store, revision, revision, CarrierSchedule, Dependencies)


def StatusCarriers(store):
    with Ledger(store) as state:
        return ReadFeatureAssessment(state, SCOPE)
