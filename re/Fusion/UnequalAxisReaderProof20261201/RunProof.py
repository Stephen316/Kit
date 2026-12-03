"""Reproduce the campaign-specific exact identity proof and compare archived API observations."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import sys
import time

checkout = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(checkout / "src"), str(checkout / "re/Fusion/Study")]

from Counterexamples import counterexamples
from ReadProof import close, prove_archive, require


def digest(payload):
    return sha256(payload).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def rows_from(campaign):
    capture = read(campaign / "Capture.json")
    sources = {
        archive["file"]: (case, archive)
        for case in capture["cases"] for archive in case["archives"]
    }
    manifest = read(campaign / "Evidence/Corpus.json")
    framed = read(campaign / "Evidence/Framing.json")
    framing = {(row["file"], row["object_id"]): row for row in framed["point_providers"]}
    raw_members = {(row["file"], row["member"]): row for row in framed["members"]}
    require(len(sources) == len(manifest["assets"]) == 46 and len(framing) == len(raw_members) == 92,
            "Campaign roster or raw evidence count changed")
    for item in manifest["assets"]:
        path = checkout / item["path"]
        require(path.parent == campaign / "Native" and path.name in sources, "Manifest source leaves the campaign")
        case, archive = sources.pop(path.name)
        payload = path.read_bytes()
        require(digest(payload) == item["sha256"] == archive["sha256"]
                and len(payload) == item["size_bytes"] == archive["size"], "Pinned source archive changed")
        phase = (
            "edit_first" if path.name.endswith("_edit_first.f3d")
            else "edit_second" if path.name.endswith("_edit_second.f3d")
            else "restore_second" if path.name.endswith("_restored.f3d")
            else "baseline"
        )
        observation = next(record["value"] for record in case["observations"] if record["stage"] == phase)
        yield path, case, observation, phase, payload, framing, raw_members
    require(not sources, "Manifest missed source evidence")


def compare(campaign):
    rows = []
    for path, case, native, phase, payload, framing, raw_members in rows_from(campaign):
        proof = prove_archive(payload)
        axis, angles, body = (proof[key] for key in ("axis", "angles", "body"))
        raw_records = [framing.pop((path.name, point["provider"])) for point in axis["ordered_points"]]
        asset_path = raw_records[0]["file"]
        history, snapshot = tuple(
            next(row for (file, member), row in raw_members.items() if file == asset_path and member.endswith("/" + body[key]))
            for key in ("history_part", "snapshot_part")
        )
        for member in (history, snapshot):
            del raw_members[(path.name, member["member"])]
        checks = {
            "archived_prefix_crosscheck": len(raw_records) == 2 and all(
                recorded["prefix_hex"] == point["prefix_hex"] and recorded["method"] == 10
                for recorded, point in zip(raw_records, axis["ordered_points"], strict=True)
            ),
            "archive_member_binding": (
                history["sha256"] == body["history_sha256"] and snapshot["sha256"] == body["snapshot_sha256"]
                and history["prefix"] == snapshot["prefix"] == "ASM BinaryFile4"
            ),
            "axis_origin": close(axis["origin_cm"], native["axis"]["origin_cm"]),
            "axis_direction": close(axis["direction"], native["axis"]["direction"]),
            "first_angle": close((angles[0][2],), (native["first"],)),
            "second_angle": close((angles[1][2],), (native["second"],)),
            "solid": native["body_count"] == 1 and native["solid"] is True,
            "operation": native["operation"] == 3 and native["project_axis"] is False,
            "volume": close((body["volume_cm3"],), (native["volume_cm3"],)),
            "area": close((body["area_cm2"],), (native["area_cm2"],)),
            "centroid": close(body["centroid_cm"], native["center_cm"]),
        }
        require(all(checks.values()), f"{path.name} failed: {[key for key, value in checks.items() if not value]}")
        rows.append({"file": path.name, "archive_sha256": digest(payload), "case": case["id"], "stage": phase,
                     "campaign_holdout": case["id"].startswith("holdout"),
                     "uninspected_holdout_stage": case["id"].startswith("holdout") and phase != "baseline",
                     "proof": proof, "checks": checks})
    require(not framing and not raw_members, "Some archived framing observations remain unbound")
    return rows


def check_replays(directory, campaign):
    strict = read(directory / "Strict/summary.json")
    fallback = read(directory / "Fallback/summary.json")
    expected = read(campaign / "Evidence/Corpus.json")
    pinned = {entry["path"]: entry for entry in expected["assets"]}
    reason = "Native Fusion projection requires a sketch followed by one extrusion"
    require(strict["allow_partial"] is False and fallback["allow_partial"] is True
            and strict["corpus_revision"] == fallback["corpus_revision"] == expected["source_revision"]
            and strict["manifest_sha256"] == fallback["manifest_sha256"] == digest((campaign / "Evidence/Corpus.json").read_bytes())
            and strict["sdk_revision"] == fallback["sdk_revision"]
            and strict["sdk_sources_sha256"] == fallback["sdk_sources_sha256"],
            "Deterministic reader runs lack identical source and SDK pins")
    require(len(strict["assets"]) == len(fallback["assets"]) == len(pinned) == 46,
            "Deterministic reader run lacks the campaign roster")
    for strict_row, fallback_row in zip(strict["assets"], fallback["assets"], strict=True):
        asset = pinned[strict_row["path"]]
        require(strict_row["path"] == fallback_row["path"] and strict_row["outcome"] == "rejected"
                and strict_row["reason"] == reason and fallback_row["outcome"] == "decoded"
                and fallback_row["reader_mode"] == "partial", "Strict refusal or explicit fallback changed")
        out = directory / "Fallback" / fallback_row["directory"]
        receipt = read(out / "receipt.json")
        raw = (out / "document.json").read_bytes()
        require(receipt["source"] == asset and receipt["strict_rejection"] == reason
                and receipt["sdk_sources_sha256"] == fallback["sdk_sources_sha256"]
                and receipt["native_acceptance"] == "not_established" and receipt["portable_complete"] is False
                and digest(raw) == receipt["neutral_sha256"] == fallback_row["neutral_sha256"]
                and json.loads(raw)["metadata"]["kit.research_read_status"] == "unqualified",
                "Fallback receipt loses qualification or source binding")
    return {"source_revision": strict["corpus_revision"], "sdk_revision": strict["sdk_revision"],
            "sdk_sources_sha256": strict["sdk_sources_sha256"], "manifest_sha256": strict["manifest_sha256"],
            "strict": strict["counts"], "fallback": fallback["counts"], "strict_reason": reason}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replays", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    campaign = checkout / "re/Fusion/UnequalAxis20261127"
    started = time.monotonic()
    rows = compare(campaign)
    negatives = counterexamples(campaign)
    replays = check_replays(args.replays, campaign)
    report = {
        "confidence": {"typed_prefix_byte_assignment": "confirmed",
                       "bounding_box_index_runtime_meaning": "partial",
                       "selected_source_operand_identity": "confirmed",
                       "active_and_saved_body_identity": "confirmed",
                       "public_strict_projection": "not established",
                       "native_output_acceptance": "not established"},
        "rows": rows, "counterexamples": negatives, "replay": replays,
        "summary": {
            "source_archives": len(rows),
            "campaign_holdout_archives": sum(row["campaign_holdout"] for row in rows),
            "uninspected_holdout_stages": sum(row["uninspected_holdout_stage"] for row in rows),
            "nonzero_prefix_providers": sum(point["boundingbox_index"] != 0 for row in rows for point in row["proof"]["axis"]["ordered_points"]),
            "archives_with_nonzero_prefix": sum(any(point["boundingbox_index"] != 0 for point in row["proof"]["axis"]["ordered_points"]) for row in rows),
            "archived_field_comparisons": sum(len(row["checks"]) for row in rows),
            "counterexample_outcomes": Counter(row["outcome"] for row in negatives),
        },
        "proof_sources_sha256": {
            name: digest(Path(__file__).with_name(name).read_bytes())
            for name in ("RunProof.py", "ReadProof.py", "Counterexamples.py")
        },
    }
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"summary": report["summary"], "replays": replays, "seconds": time.monotonic() - started}))


if __name__ == "__main__":
    main()
