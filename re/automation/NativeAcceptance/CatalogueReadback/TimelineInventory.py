# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from collections import Counter
from hashlib import sha256

from NativeAcceptance.SolidWorksProjection import FeatureType


def InventoryKey(row):
    return row["name"], row["type"], row["suppressed"]


def SourceSpans(step, archive):
    spans = []
    if step.provenance is not None:
        for span in step.provenance.spans:
            data = archive.get(span.stream)
            end = span.offset + span.length
            if data is None or not 0 <= span.offset < end <= len(data):
                raise ValueError(f"invalid timeline provenance for {step.id}")
            spans.append(dict(stream=span.stream, offset=span.offset, length=span.length,
                              record_kind=span.record_kind,
                              sha256=sha256(data[span.offset:end]).hexdigest()))
    return spans


def TimelineInventory(document, observed, data):
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseKeywords

    archive = SldprtArchive.from_bytes(data)
    _, keywords = ParseKeywords(archive.require("swXmlContents/KeyWords"))
    by_owner = {}
    for item in keywords:
        by_owner.setdefault(item.object_id, []).append(item.properties)
    native = [{key: row[key] for key in ("name", "type", "suppressed")}
              for row in observed["feature_tree"]]
    decoded = []
    for step in document.feature_timeline:
        native_id = step.attributes.get("native_object_id")
        decoded.append(dict(name=step.name, type=FeatureType(step), suppressed=step.suppressed,
                            owner=step.id, native_object_id=native_id, order=step.order,
                            opaque=type(step.definition).__name__ == "NativeFeatureDefinition",
                            keyword_rows=by_owner.get(native_id, []),
                            source_spans=SourceSpans(step, archive)))
    observed_keys = [InventoryKey(row) for row in native]
    decoded_keys = [InventoryKey(row) for row in decoded]
    counts = Counter(observed_keys)
    decoded_counts = Counter(decoded_keys)
    unique = {key for key, count in counts.items() if count == decoded_counts[key] == 1}
    missing = counts - decoded_counts
    extra = decoded_counts - counts
    for row in decoded:
        key = InventoryKey(row)
        row["native_order"] = observed_keys.index(key) if key in unique else None
    timeline_ids = {row["native_object_id"] for row in decoded}
    return dict(
        native_rows=native,
        unprojected_keyword_rows=[row for owner, rows in sorted(by_owner.items())
                                  if owner not in timeline_ids for row in rows],
        decoded_rows=decoded,
        unmatched_native=[dict(name=k[0], type=k[1], suppressed=k[2], count=n)
                          for k, n in sorted(missing.items())],
        unmatched_decoded=[dict(name=k[0], type=k[1], suppressed=k[2], count=n)
                           for k, n in sorted(extra.items())],
        ambiguous=[dict(name=k[0], type=k[1], suppressed=k[2],
                        native_count=counts[k], decoded_count=decoded_counts[k])
                   for k in sorted(counts.keys() | decoded_counts.keys())
                   if max(counts[k], decoded_counts[k]) > 1],
        roster_matches=not missing and not extra,
        order_matches=observed_keys == decoded_keys,
        shared_order_matches=([k for k in observed_keys if k in unique]
                              == [k for k in decoded_keys if k in unique]),
        semantic_qualification="unverified",
    )


def SummarizeTimelines(cases):
    reports = [
        item["timeline_inventory"]
        for case in cases for item in case["files"]
        if "timeline_inventory" in item
    ]
    if not reports:
        return None
    return dict(compared_files=len(reports),
                roster_passed=sum(item["roster_matches"] for item in reports),
                order_passed=sum(item["order_matches"] for item in reports),
                ambiguous_files=sum(bool(item["ambiguous"]) for item in reports))
