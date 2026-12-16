# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json

from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
from InferenceGrid.Authoring.ReadCases import MakeCase


def ReadHistory(Entries, Revision):
    seen = set()
    accepted = set()
    failures = defaultdict(dict)
    for entry in Entries:
        directory = Path(entry["run"])
        raw = (directory / "AuthoringPlan.json").read_bytes()
        if sha256(raw).hexdigest() != entry["hashes"]["AuthoringPlan.json"]:
            raise ValueError("refill plan changed")
        plan = json.loads(raw)
        seen.update(plan["samples"])
        report = directory / "CatalogueResult.json"
        if plan["source_revision"] != Revision or not report.exists():
            continue
        result = json.loads(report.read_bytes())
        if result["plan_sha256"] != plan["inputs_sha256"]:
            raise ValueError("refill evidence refers to another plan")
        for identity, sample in result["samples"].items():
            recipe = plan["samples"][identity]["case"]["recipe"]
            if sample.get("native_rejection") and sample["status"] == "failed":
                failures[recipe][identity] = sample["native_rejection"]
            elif sample.get("native_verified") is True or sample["status"] in (
                "read", "decode_unresolved"
            ):
                accepted.add(recipe)
    holds = {}
    for recipe, reasons in sorted(failures.items()):
        if recipe in accepted:
            continue
        reason, count = Counter(reasons.values()).most_common(1)[0]
        if count >= 2:
            holds[recipe] = {"reason": reason, "distinct_cases": count}
    return seen, holds


def NextGrid(Catalogue, Revision, Entries, Reserved, Excluded):
    seen, holds = ReadHistory(Entries, Revision)
    seen.update(Reserved)
    blocked = set(Excluded).union(holds)
    diagnostics = {"source_revision": Revision, "holds": holds, "excluded": sorted(Excluded)}
    for mode in ("qualification", "discovery", "holdout"):
        plan = BuildAuthorPlan(
            {"solidworks": Catalogue}, Revision, ModeValue=mode, GridValue="three-values"
        )
        groups = defaultdict(list)
        for identity, sample in plan["samples"].items():
            case = sample["case"]
            if identity in seen or case["recipe"] in blocked:
                continue
            override = {
                "application": "solidworks",
                "feature": sample["feature"],
                "parameters": case["parameters"],
                "options": {k: v for k, v in case["options"].items() if k != "program"},
            }
            rebuilt = MakeCase("solidworks", sample["feature"], override, mode, Required=True)
            if rebuilt != sample:
                raise ValueError("refill case did not round-trip through the authoring validator")
            groups[case["recipe"]].append((identity, override))
        if groups:
            selected = []
            for index in range(max(map(len, groups.values()))):
                for recipe in sorted(groups):
                    if index < len(groups[recipe]):
                        selected.append(groups[recipe][index])
            selected = selected[:128]
            return dict(diagnostics, mode=mode, identities=[key for key, _ in selected],
                        cases=[case for _, case in selected])
    return dict(diagnostics, mode=None, identities=[], cases=[])
