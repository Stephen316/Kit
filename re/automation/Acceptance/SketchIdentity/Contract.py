import re

KKind = "capture.sketch-identity.solidworks"
KRule = "SketchIdentity@1"


def check_request(value):
    if set(value) != {"schema", "role", "split_receipt_sha256", "samples"} or value["schema"] != "kit-sketch-identity-request/1" or value["role"] != "discovery":
        raise ValueError("SketchIdentity requires the registered discovery contract")
    if not isinstance(value["split_receipt_sha256"], str) or re.fullmatch("[0-9a-f]{64}", value["split_receipt_sha256"]) is None:
        raise ValueError("discovery selection receipt hash required")
    samples = value["samples"]
    if not isinstance(samples, list) or not 1 <= len(samples) <= 2:
        raise ValueError("one or two discovery samples required")
    seen = set()
    for sample in samples:
        if set(sample) != {"role", "input", "sha256", "recipe"} or sample["role"] != "discovery" or sample["recipe"] not in {"P01", "P03", "P04"} or sample["input"] not in {"native.0", "native.1"} or sample["input"] in seen or re.fullmatch("[0-9a-f]{64}", sample["sha256"]) is None:
            raise ValueError("discovery input membership differs")
        seen.add(sample["input"])
    return value
