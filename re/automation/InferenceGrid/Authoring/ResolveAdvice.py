# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256

from LastResort import Advise, KRecipeBuilders, Outcome, PROBES, REASONS
from Records import digest
from Sessions import write_private


FIELD_KINDS = {"dimension", "operation", "reference"}


def Suggest(ctx, failure):
    if not ctx.config.get("advice"):
        return Outcome("disabled")
    ctx.check()
    try:
        feature = failure["feature"]
        reason = failure["reason"]
        kind = failure.get("field_kind", "operation")
        if (
            failure["status"] != "held"
            or failure["deterministic_exhausted"] is not True
            or failure["native_exhausted"] is not True
            or kind not in FIELD_KINDS
            or feature not in KRecipeBuilders
            or "solidworks" not in KRecipeBuilders[feature]["applications"]
            or reason not in REASONS
        ):
            return Outcome("insufficient_evidence")
        counts = failure["counts"]
        if not isinstance(counts, dict) or set(counts) != PROBES:
            return Outcome("insufficient_evidence")
        if any(type(value) is not int or not 0 <= value <= 1000000 for value in counts.values()):
            return Outcome("insufficient_evidence")
        discovery = counts["discovery_cases"]
        holdout = counts["holdout_cases"]
        if (
            discovery < 1
            or discovery + holdout < 2
            or discovery + holdout > len(ctx.recipes.get(feature, ()))
            or counts["varied_fields"] < 1
            or (reason == "ambiguous" and counts["candidate_count"] < 2)
            or (reason == "refuted" and holdout < 1)
        ):
            return Outcome("insufficient_evidence")
    except (KeyError, TypeError):
        return Outcome("insufficient_evidence")

    receipt = dict(
        feature=feature,
        status="held",
        reason=reason,
        field_kind=kind,
        snapshot=ctx.snapshot,
        epoch=ctx.epoch,
        deterministic_exhausted=True,
        native_exhausted=True,
        counts=counts.copy(),
    )
    name = "Unresolved-" + digest(receipt) + ".json"
    path = ctx.folder / name
    ctx.check()
    # Deterministic receipts make concurrent or interrupted reviews share the same reservation.
    write_private(path, receipt)
    finding = dict(receipt, evidence_path=name, evidence_sha256=sha256(path.read_bytes()).hexdigest())
    return Advise(ctx.path, ctx.folder, finding, current=ctx.check)
