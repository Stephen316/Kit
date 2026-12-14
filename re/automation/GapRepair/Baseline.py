import re
from threading import Lock

from CatalogueReplay import json_bytes, sha256
from GapRepair.FailureReport import write_evidence
from InferenceGrid.Authoring.DecodeCapture import DecodeCapture
from InferenceGrid.BuilderDevelopment.Generation.GenerationPaths import CheckComponents
from InferenceInputs import parse_metadata, read_file


MAX_RECORD_BYTES = 96 * 1024 * 1024
KEY_LOCKS = tuple(Lock() for _ in range(64))


def baseline(raw, name, bound, cache, identity):
    if cache is None:
        return DecodeCapture(raw, "solidworks", name, bound)
    if not isinstance(identity, str) or not re.fullmatch(r"[a-f0-9]{64}", identity):
        raise ValueError("baseline cache requires the pinned decoder identity")
    digest = sha256(raw)
    if digest != bound["source_sha256"]:
        raise ValueError("baseline bytes differ from their native evidence binding")
    binding = {"version": 1, "decoder_sha256": identity, "source_sha256": digest,
               "native_sha256": sha256(json_bytes(bound))}
    key = sha256(json_bytes(binding))
    cache = CheckComponents(cache)
    cache.mkdir(parents=True, mode=0o700, exist_ok=True)
    path = CheckComponents(cache / (key + ".json"))
    with KEY_LOCKS[int(key[:2], 16) % len(KEY_LOCKS)]:
        return cached_baseline(path, binding, raw, name, bound)


def cached_baseline(path, binding, raw, name, bound):
    try:
        record = parse_metadata(read_file(path, MAX_RECORD_BYTES))
    except FileNotFoundError:
        result, neutral = DecodeCapture(raw, "solidworks", name, bound)
        payload = {"result": {key: value for key, value in result.items() if key != "file"},
                   "neutral": neutral}
        encoded = json_bytes(payload)
        record = {"binding": binding, "payload_sha256": sha256(encoded), "payload": payload}
        if len(encoded) + 1024 <= MAX_RECORD_BYTES:
            serialized = json_bytes(record)
            try:
                parse_metadata(serialized)
            except ValueError:
                return result, neutral
            write_evidence(path, record)
        return result, neutral
    payload = record["payload"]
    result = payload["result"]
    neutral = payload["neutral"]
    if (
        record["binding"] != binding
        or record["payload_sha256"] != sha256(json_bytes(payload))
        or result["source_sha256"] != binding["source_sha256"]
        or any(result["native_source_evidence"].get(key) != bound[key] for key in
               ("source_sha256", "capture_result_sha256", "report_sha256",
                "bundle_sha256", "verification_mode", "independent"))
        or (neutral is None and (result["status"] != "unsupported" or "neutral_sha256" in result))
        or (neutral is not None and (not isinstance(neutral, str) or result["status"] not in {"read", "unresolved"}
                                     or result["neutral_sha256"] != sha256(neutral.encode("utf-8"))))
    ):
        raise ValueError("stored baseline differs from its capture binding")
    return {**result, "file": name}, neutral
