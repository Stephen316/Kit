# SPDX-License-Identifier: MIT
"""Prove a subset of finite-domain impossibilities without generating cases."""

import argparse
import hashlib
import json
import re
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REVISION = "aeccd708818bce5b566d24926e7d8e5df073d6c1"


def pointer(key):
    return "/" + key.replace("~", "~0").replace("/", "~1")


def integer_control(control, examples):
    unit = control.get("unit", "").lower()
    notes = control.get("notes", "")
    declared = unit != "bitmask" and (unit in {"count", "integer"} or bool(re.search(r"\binteger\b", notes, re.I)))
    bounds = (control.get("min"), control.get("max"))
    values = [case.get("values", {}).get(control.get("name")) for case in examples]
    if not declared or any(type(value) is not int for value in (*bounds, *values)):
        return None
    if bounds[0] > bounds[1] or len(values) != 3:
        return None
    return bounds, values


def audit_control(control, examples):
    parsed = integer_control(control, examples)
    if parsed is None:
        return None
    (lower, upper), values = parsed
    seen = set(values)
    # Drafts define linear extrapolation as the one-step operation 2a-b.
    midpoints = {Fraction(a + b, 2) for a in seen for b in seen if a != b}
    extrapolations = {2 * a - b for a in seen for b in seen if a != b}
    excluded = {int(value) for value in seen | midpoints | extrapolations
                if lower <= value <= upper and Fraction(value).denominator == 1}
    return {
        "control": control["name"],
        "unit": control["unit"],
        "minimum": lower,
        "maximum": upper,
        "examples": values,
        "excluded_in_domain": sorted(excluded),
        "eligible_count_upper_bound": upper - lower + 1 - len(excluded),
    }


def build_report(revision, variations):
    files = sorted((ROOT / "Drafts").glob("*.draft.json"))
    result = {"schema_version": 1, "source_revision": revision,
              "requested_distinct_variations": variations, "inputs": {}, "families": {}, "blocked": []}
    for path in files:
        raw = path.read_bytes()
        result["inputs"][path.name] = hashlib.sha256(raw).hexdigest()
        family = json.loads(raw)
        family_name = family["_meta"]["family"]
        counts = {"scopes": 0, "audited_scopes": 0, "proven_blocked_scopes": 0}
        for scope, entry in sorted(family.items()):
            if scope == "_meta":
                continue
            counts["scopes"] += 1
            controls = entry["controls"]
            audits = [item for control in controls if (item := audit_control(control, entry["examples"])) is not None]
            if audits:
                counts["audited_scopes"] += 1
            reasons = []
            for audit in audits:
                if audit["eligible_count_upper_bound"] == 0:
                    reasons.append("no numeric value remains after example exclusions")
                if len(controls) == 1:
                    if audit["eligible_count_upper_bound"] < 2:
                        reasons.append("fewer than two distinct held-out cases remain")
                    if audit["maximum"] - audit["minimum"] + 1 < variations + 2:
                        reasons.append("domain cannot contain distinct variations and two disjoint held-out cases")
            if reasons:
                counts["proven_blocked_scopes"] += 1
                result["blocked"].append({"scope": scope, "draft": f"Drafts/{path.name}",
                                          "pointer": pointer(scope), "controls": audits,
                                          "reasons": sorted(set(reasons))})
        result["families"][family_name] = counts
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-revision", default=DEFAULT_REVISION)
    parser.add_argument("--variations", type=int, default=8)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("Feasibility.json"))
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.source_revision) or args.variations < 1:
        parser.error("source revision must be a full lowercase git SHA and variations must be positive")
    report = build_report(args.source_revision, args.variations)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{sum(x['scopes'] for x in report['families'].values())} scopes; "
          f"{sum(x['audited_scopes'] for x in report['families'].values())} with audited integer controls; "
          f"{len(report['blocked'])} proven blocked")


if __name__ == "__main__":
    main()
