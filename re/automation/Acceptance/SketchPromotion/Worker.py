import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from Inventory import inventory
from Source import source_identity


def main():
    request = json.load(sys.stdin)
    if request["role"] != "discovery":
        raise ValueError("only declared discovery inputs are permitted")
    root = Path(request["root"]).resolve(strict=True)
    before = source_identity(root, request["revision"])
    raw = Path(request["path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != request["sha256"]:
        raise ValueError("input hash mismatch")
    sys.path.insert(0, str(root / "src"))
    from convert import open_document
    from convert.adapters.solidworks.Core.TypedResolved.Lines.IsLineState import IsLineState

    facts = []
    names = ("dims", "f590", "coinc", "f5d8", "f580", "f598", "f588")
    guard = root / "src/convert/adapters/solidworks/Core/TypedResolved/Lines/CheckLineScope.py"

    def trace(frame, event, result):
        function = frame.f_code.co_name
        if function not in ("CheckLineScope", "ReadDepthOwner", "ReadExtrude", "BindLineLoop", "WithTypedNative"):
            return None
        source = Path(frame.f_code.co_filename).resolve()
        if source == guard and function == "CheckLineScope":
            if event == "call":
                fields = frame.f_locals["FieldsValue"]
                facts.append({
                    "event": "scope",
                    "predicates": {name: IsLineState(fields[name]) for name in names},
                    "inventory": inventory({name: fields[name] for name in names}),
                })
            elif event == "exception":
                facts.append({"event": "scope_exception", "type": result[0].__name__})
        if source.is_relative_to(root / "src/convert/adapters/solidworks") and event == "return":
            if frame.f_code.co_name in ("ReadDepthOwner", "ReadExtrude", "BindLineLoop", "WithTypedNative"):
                facts.append({
                    "event": "return", "function": frame.f_code.co_name,
                    "type": type(result).__name__,
                    "original_model": result is frame.f_locals.get("Model") if frame.f_code.co_name == "WithTypedNative" else None,
                })
        return trace

    sys.settrace(trace)
    try:
        document = open_document(
            raw, source_format="solidworks.sldprt", strict=True,
            include_brep=False, include_tessellation=False,
        )
        neutral = document.to_json(indent=None).encode()
    finally:
        sys.settrace(None)
    imported = [
        Path(module.__file__).resolve()
        for name, module in tuple(sys.modules.items())
        if (name == "convert" or name.startswith("convert.") or name == "interchange" or name.startswith("interchange."))
        and getattr(module, "__file__", None)
    ]
    if not imported or any(not path.is_relative_to(root / "src") for path in imported):
        raise ValueError("decoder imports escaped pinned source")
    if source_identity(root, request["revision"]) != before:
        raise ValueError("source changed during diagnostic")
    print(json.dumps({
        "source": before, "raw_sha256": request["sha256"],
        "neutral_sha256": hashlib.sha256(neutral).hexdigest(), "facts": facts,
        "extrusion_features": sum(type(step.definition).__name__ == "ExtrusionFeature" for step in document.feature_timeline),
        "portable_complete": False, "native_acceptance": "not_established",
    }, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"diagnostic_error": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
