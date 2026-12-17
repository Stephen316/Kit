import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SketchPromotion"))
from Source import source_identity


def main():
    request = json.load(sys.stdin)
    if request["role"] != "discovery":
        raise ValueError("discovery declaration required before input read")
    root = Path(request["root"]).resolve(strict=True)
    before = source_identity(root, request["revision"])
    raw = Path(request["path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != request["sha256"]:
        raise ValueError("archive source hash mismatch")
    sys.path.insert(0, str(root / "src"))
    from convert import open_document
    sketches = []
    active = set()

    def plain(value):
        from collections.abc import Mapping
        if hasattr(value, "FieldsValue") and hasattr(value, "ClassValue"):
            if id(value) in active:
                return {"class": value.ClassValue.NameValue, "cycle": True}
            active.add(id(value))
            result = {"class": value.ClassValue.NameValue, "fields": plain(value.FieldsValue)}
            active.remove(id(value))
            return result
        if isinstance(value, Mapping):
            return {key: plain(item) for key, item in value.items()}
        if isinstance(value, (tuple, list)):
            return [plain(item) for item in value]
        if value is None or type(value) in (str, int, float, bool):
            return value
        return {"unsupported_python_type": type(value).__name__}

    def trace(frame, event, result):
        if event == "call" and frame.f_code.co_name == "BindLineLoop" and Path(frame.f_code.co_filename).resolve().is_relative_to(root / "src"):
            node = frame.f_locals["NodeValue"].FieldsValue.get("pd_f80")
            if node is not None:
                sketches.append(plain(node))
        return trace

    sys.settrace(trace)
    try:
        document = open_document(raw, source_format="solidworks.sldprt", strict=True, include_brep=False, include_tessellation=False)
    finally:
        sys.settrace(None)
    if source_identity(root, request["revision"]) != before:
        raise ValueError("decoder changed during archive observation")
    modules = [Path(module.__file__).resolve() for name, module in tuple(sys.modules.items()) if (name == "convert" or name.startswith("convert.") or name == "interchange" or name.startswith("interchange.")) and getattr(module, "__file__", None)]
    if not modules or any(not path.is_relative_to(root / "src") for path in modules):
        raise ValueError("decoder imports escaped pinned source")
    print(json.dumps({"source": before, "sketches": sketches, "neutral_sha256": hashlib.sha256(document.to_json(indent=None).encode()).hexdigest()}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"error_class": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
