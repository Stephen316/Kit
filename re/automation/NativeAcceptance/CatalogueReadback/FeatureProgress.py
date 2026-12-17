# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from collections import Counter, defaultdict

from NativeAcceptance.SolidWorksProjection import METADATA_TYPES


def InventoryProgress(cases):
    groups = defaultdict(list)
    for case in cases:
        if not case["files"]:
            raise ValueError("empty checkpoint archive roster")
        groups[case["feature"]].extend(case["files"])
    return {feature: Assess(files) for feature, files in sorted(groups.items())}


def Assess(files):
    blockers = Counter()
    opaque = Counter()
    retained = Counter()
    failures = Counter()
    missing = Counter()
    extra = Counter()
    matched = 0
    ordered = 0
    for item in files:
        inventory = item["timeline_inventory"]
        rows = inventory["decoded_rows"]
        owners = [row["owner"] for row in rows]
        unique = (bool(rows) and all(owners) and len(owners) == len(set(owners))
                  and not inventory["ambiguous"])
        if not unique:
            blockers["missing_or_ambiguous_identity"] += 1
        for key, counts in (("unmatched_native", missing), ("unmatched_decoded", extra)):
            for row in inventory[key]:
                counts[row["type"]] += row["count"]
        if not inventory["roster_matches"]:
            blockers["timeline_membership"] += 1
        elif not inventory["order_matches"]:
            blockers["timeline_order"] += 1
        elif unique:
            if all(row["order"] == row["native_order"] for row in rows):
                ordered += 1
            else:
                blockers["timeline_ordinal"] += 1
        if not item["checks"] or not item["matched"]:
            blockers["native_field_comparison"] += 1
        else:
            matched += 1
        failures.update(check["field"] for check in item["checks"] if check["status"] != "passed")
        for row in rows:
            if row["opaque"]:
                opaque[row["type"]] += 1
        for issue in item["unresolved"]:
            if issue["reason"] == "retained_bytes_are_not_portable_semantics":
                retained[issue["path"].split("/")[1]] += 1
    gaps = Counter(issue["reason"] for item in files for issue in item["unresolved"])
    if failures or matched != len(files):
        action = "repair_measured_fields"
    elif ordered != len(files):
        action = "reconcile_native_timeline"
    elif gaps or opaque:
        action = "resolve_portable_semantics"
    else:
        action = "require_independent_acceptance"
    return dict(
        archives=len(files), distinct_sources=len({item["source_sha256"] for item in files}),
        measured_matches=matched, ordered_inventory_matches=ordered,
        measured_inventory_verified=not blockers, comparison_blockers=blockers,
        failed_fields=failures, missing_native_types=missing, extra_decoded_types=extra,
        opaque_metadata={k: v for k, v in opaque.items() if k in METADATA_TYPES},
        opaque_modeling={k: v for k, v in opaque.items() if k not in METADATA_TYPES},
        retained_by_section=retained, unresolved=gaps, next_action=action,
    )
