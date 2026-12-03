"""Exercise eight unsupported or contradictory requests at the research writer boundary."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from convert import open_document
from EditSpan import edit, prepare


def check(name, run, message):
    try:
        run()
    except ValueError as error:
        if message not in str(error):
            raise
        return {"case": name, "reason": str(error)}
    raise ValueError(f"{name}: accepted a request that must refuse")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("unused_receipt", type=Path)
    args = parser.parse_args()
    base = args.checkout / "re/Fusion/Reconstruction/CircularSpans"
    (original, reverse) = (
        (base / "Controls" / "Original" / f"Disc{feature}.f3d").read_bytes()
        for feature in ("TwoSided", "Flip")
    )
    source, reversed_source = map(open_document, (original, reverse))
    desired = prepare(source, "along", 34.75)[0]
    body = desired.bodies[0]
    altered_body = replace(body, topology=replace(body.topology, volume=10))
    desired_step = desired.feature_timeline[-1]
    stale_digest = replace(desired.source, sha256="0" * 64)
    changed_step = replace(desired_step, name="Unexpected feature name")
    refusals = [
        check("zero", lambda: prepare(source, "along", 0), "finite nonzero"),
        check("nonfinite", lambda: prepare(source, "along", float("inf")), "finite nonzero"),
        check("negative_against", lambda: prepare(source, "against", -5), "preserve its sign"),
        check("positive_reverse", lambda: prepare(reversed_source, "along", 5), "preserve its sign"),
        check("missing_role", lambda: prepare(reversed_source, "against", 5), "role is absent"),
        check(
            "stale_volume", lambda: edit(original, "along", replace(desired, bodies=(altered_body,))),
            "outside the selected distance edit",
        ),
        check(
            "source_digest", lambda: edit(original, "along", replace(desired, source=stale_digest)),
            "outside the selected distance edit",
        ),
        check(
            "changed_feature", lambda: edit(
                original, "along", replace(desired, feature_timeline=(*desired.feature_timeline[:-1], changed_step))
            ),
            "outside the selected distance edit",
        ),
    ]
    report = {
        "source_sha256": [sha256(payload).hexdigest() for payload in (original, reverse)],
        "refusals": refusals,
    }
    with args.unused_receipt.open("x", encoding="utf-8", newline="\n") as receipt:
        receipt.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"{len(refusals)} incompatible requests refused")


if __name__ == "__main__":
    main()
