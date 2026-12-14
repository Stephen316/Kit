import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from CatalogueReplay import METADATA_LIMIT, pinned_file
from ApplicationWorkers.ApplicationProtocol import write_new


def load(path, digest):
    return json.loads(pinned_file(path, digest, METADATA_LIMIT))


def child(root, relative):
    path = root / relative
    if Path(relative).is_absolute() or ".." in Path(relative).parts or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("replay metadata path escapes its root")
    return path


def group(catalogue, replay_path, replay_sha, output):
    replay = load(replay_path, replay_sha)
    original_raw = pinned_file(catalogue, replay["source_catalogue_sha256"], METADATA_LIMIT)
    if hashlib.sha256(original_raw).hexdigest() != replay["source_catalogue_sha256"]:
        raise ValueError("replay does not bind this original catalogue result")
    original = json.loads(original_raw)
    root = replay_path.parent
    before, after = Counter(), Counter()
    changed, archives = [], []
    for case in replay["cases"]:
        if not re.fullmatch("solidworks:[0-9a-f]{16}", case["sample"]):
            raise ValueError("unexpected replay sample identity")
        record = load(child(root, case["path"]), case["sha256"])
        for entry in record["archives"]:
            old, new = entry["previous"], entry["replay"]
            before.update(item["reason"] for item in old["unresolved"])
            after.update(item["reason"] for item in new["unresolved"])
            archives.append({"sample": case["sample"], "file": new["file"], "source_sha256": new["source_sha256"],
                             "before_count": len(old["unresolved"]), "after_count": len(new["unresolved"]),
                             "neutral_unchanged": old["neutral_sha256"] == new["neutral_sha256"]})
            if old["neutral_sha256"] == new["neutral_sha256"]:
                continue
            envelope = load(child(root / case["sample"].split(":")[1], entry["document"]["path"]), entry["document"]["sha256"])
            neutral = json.loads(envelope["document_json"])
            if hashlib.sha256(envelope["document_json"].encode()).hexdigest() != new["neutral_sha256"]:
                raise ValueError("replay neutral digest mismatch")
            feature = next(item for item in neutral["feature_timeline"]["$tuple"] if item["name"] == "RecipeFeature")
            parameter = next(item for item in neutral["parameters"]["$tuple"] if item["owner_id"] == feature["id"] and item["name"] == "D1")
            changed.append({"sample": case["sample"], "file": new["file"], "source_sha256": new["source_sha256"],
                            "definition": feature["definition"], "parameter_value": parameter["value"],
                            "parameter_attributes": parameter["attributes"], "provenance": parameter["provenance"]})
    result = {"schema": 1, "scope_id": "A08c-MoveBodyDecode", "original_catalogue_sha256": hashlib.sha256(original_raw).hexdigest(),
              "original_plan_sha256": original["plan_sha256"], "replay_sha256": replay_sha,
              "decoder_identity_sha256": replay["decoder_identity_sha256"], "archives": archives,
              "before_reason_counts": dict(sorted(before.items())), "after_reason_counts": dict(sorted(after.items())),
              "before_total": sum(before.values()), "after_total": sum(after.values()),
              "changed_archives": changed, "native_recapture": False,
              "portable_complete": False, "native_acceptance": "not_established",
              "remaining_root_causes": {"native_only_record": "structural and unsupported native record semantics remain",
                  "retained_bytes_are_not_portable_semantics": "opaque source bytes and native payloads remain",
                  "reader_diagnostic": "part properties require a compatible native property manager",
                  "native_source_comparison_missing_native_name": "unnamed Exploded Views receives a reader fallback display label",
                  "direction_frame_operation_require_independent_evidence": "seed extrusion direction frame and operation require independent semantic evidence",
                  "complete_source_inventory_comparison_not_established": "complete inventory comparison is not yet established",
                  "native_acceptance_unavailable": "source native qualification does not attest SDK conversion output"}}
    write_new(output, (json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
    print(json.dumps({"before": result["before_total"], "after": result["after_total"], "changed": len(changed), "archives": len(archives)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalogue-result", type=Path, required=True)
    parser.add_argument("--replay", type=Path, required=True)
    parser.add_argument("--replay-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    group(args.catalogue_result, args.replay, args.replay_sha256, args.output)
