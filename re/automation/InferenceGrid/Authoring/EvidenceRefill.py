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


def Plan(entry):
    raw = (Path(entry["run"]) / "AuthoringPlan.json").read_bytes()
    if sha256(raw).hexdigest() != entry["hashes"]["AuthoringPlan.json"]:
        raise ValueError("refill plan changed")
    return json.loads(raw)


def PendingHolds(entries):
    prior = set()
    held = {}
    for entry in entries:
        samples = Plan(entry)["samples"].values()
        features = [sample["feature"] for sample in samples]
        if (not entry.get("settled") and not entry.get("started") and not entry.get("historical")
                and not entry.get("launches") and not entry.get("adopt_process")):
            repeats = sorted(feature for feature, count in Counter(features).items()
                             if feature in prior or count > 1)
            if repeats:
                held[entry["name"]] = repeats
        prior.update(features)
    return held


def ReadHistory(Entries, Revision):
    seen = set()
    features = defaultdict(Counter)
    accepted = set()
    failures = defaultdict(dict)
    for entry in Entries:
        directory = Path(entry["run"])
        plan = Plan(entry)
        for sample in plan["samples"].values():
            features[sample["feature"]]["planned"] += 1
        seen.update(plan["samples"])
        report = directory / "CatalogueResult.json"
        if plan["source_revision"] != Revision or not report.exists():
            continue
        result = json.loads(report.read_bytes())
        if result["plan_sha256"] != plan["inputs_sha256"]:
            raise ValueError("refill evidence refers to another plan")
        for identity, sample in result["samples"].items():
            planned = plan["samples"][identity]
            features[planned["feature"]][sample["status"]] += 1
            recipe = planned["case"]["recipe"]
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
    return seen, holds, dict(features)


def NextGrid(Catalogue, Revision, Entries, Reserved, Excluded, Prepared=()):
    seen, holds, features = ReadHistory(Entries, Revision)
    seen.update(Reserved)
    blocked = set(Excluded).union(holds)
    diagnostics = {"planned_features": features, "source_revision": Revision, "holds": holds, "excluded": sorted(Excluded)}
    for mode in ("qualification", "discovery", "holdout"):
        plan = BuildAuthorPlan(
            {"solidworks": Catalogue}, Revision, ModeValue=mode, GridValue="three-values"
        )
        groups = defaultdict(list)
        prior_features = set(features).union(Prepared)
        selected_features = set(prior_features)
        routes = defaultdict(list)
        for feature, route in sorted(plan["features"]["solidworks"].items()):
            if route["status"] == "planned":
                for sample_id in route["samples"]:
                    routes[sample_id].append(feature)
        for identity, sample in plan["samples"].items():
            case = sample["case"]
            primary = sample["feature"]
            if primary in prior_features or identity in seen or case["recipe"] in blocked:
                continue
            feature = primary
            if primary in selected_features:
                feature = next((f for f in routes[identity] if f not in selected_features), None)
                if feature is None:
                    continue
            override = {
                "application": "solidworks",
                "feature": feature,
                "parameters": case["parameters"],
                "options": {k: v for k, v in case["options"].items() if k != "program"},
            }
            rebuilt = MakeCase("solidworks", feature, override, mode, Required=True)
            if rebuilt != dict(sample, feature=feature):
                raise ValueError("refill case did not round-trip through the authoring validator")
            groups[case["recipe"]].append((identity, override))
            selected_features.add(feature)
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
