# SPDX-License-Identifier: MIT
from hashlib import sha256
import json
from EvidenceRefill import PendingHolds, Plan, ReadHistory
from InferenceGrid.RecipeDiscovery.GenerateRecipes import GenerateRecipes
from OperationFields import Require
from Records import digest
from RefillCandidates import RefillCandidates


# selection consumes frozen exposure without changing capture ownership or allowances
def SelectRefill(catalogue, revision, state, record, baseline, exposure, refused, reserved=(), slots=()):
    requested = set(slots)
    Require(not requested.difference(record["registry"]["rules"]), "unknown requested rule slot")
    Require(not record["held"], "incomplete frozen exposure inventory")
    Require(state["source_pin"] == state["refill_evidence"]["source_revision"], "refill source changed")
    seen, failures, _ = ReadHistory(state["cohorts"], state["source_pin"])
    parked = PendingHolds(state["cohorts"])
    parked.update(state.get("retained_feature_holds", {}))
    parked_features = {f for features in parked.values() for f in features}
    excluded = {"P05", "revolve-cut", *state["refill_evidence"].get("excluded", []),
                *state["refill_evidence"].get("holds", {}), *failures}
    consumed = set(exposure).union(reserved)
    for cohort in state["cohorts"]:
        for sample in Plan(cohort)["samples"].values():
            if sample["application"] == "solidworks":
                if sample["feature"] in parked_features:
                    excluded.add(sample["case"]["recipe"])
    batches, held, inventories = {}, {}, {}
    assigned = {}
    for mode in ("qualification", "discovery", "holdout"):
        generated = GenerateRecipes(catalogue, revision, mode, GridValue="baseline", Excluded=excluded)
        inventories[mode] = generated["inventory"]
        for slot, rule in sorted(record["registry"]["rules"].items()):
            if requested and slot not in requested:
                continue
            if slot in assigned:
                continue
            recipe = slot.removeprefix("switch/")
            if slot in refused:
                held[slot] = "failed independent validation remains consumed"
                continue
            if recipe in excluded:
                held[slot] = "recipe remains excluded, failed or parked"
                continue
            entries = [e for e in generated["inventory"]["entries"].values()
                       if e["status"] == "ready" and e["selection"]["case"]["recipe"] == recipe
                       and e["feature"] not in parked_features]
            if not entries:
                held.setdefault(slot, "no executable builder in an allowed capture mode")
                continue
            selected = []
            for candidate in RefillCandidates(entries[0], mode, baseline):
                if candidate["identity"] in seen or consumed.intersection(candidate["tokens"]):
                    continue
                selected.append(candidate)
                consumed.update(candidate["tokens"])
                if len(selected) == 2:
                    break
            if len(selected) != 2:
                held[slot] = "fixed independent authoring pool exhausted"
                continue
            assigned[slot] = dict(rule, mode=mode, fields=record["fields"][slot],
                                  identities=[c["identity"] for c in selected])
            held.pop(slot, None)
            batch = batches.setdefault(mode, {})
            for candidate in selected:
                batch[candidate["identity"]] = candidate
    return dict(schema_version=1, baseline=baseline, source_revision=revision,
                requested_slots=sorted(requested),
                snapshot_sha256=record["registry"]["snapshot"], excluded=sorted(excluded),
                parked=parked, assigned=assigned, held=held, batches=batches,
                inventories=inventories, exposure_sha256=sha256(json.dumps(
                    sorted(exposure), separators=(",", ":")).encode()).hexdigest(),
                status="ready_for_owner" if assigned else "held",
                capture_authorized=False, native_acceptance="not_established")
