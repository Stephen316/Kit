"""Run the pinned typed reader in a separate Python process."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

REVISION = "9e622542ab662366a47eb45f7b4761c2e5682694"
REGION_TYPES = {
    "moSketchRegion_c", "moSimpleSurfIdRep_c", "moSegmLeftTrimEdgeIdRep_c",
    "moSegmRightTrimEdgeIdRep_c", "contourTrimData_c",
}


def walk(node):
    seen = set()
    pending = [node]
    while pending:
        value = pending.pop()
        if hasattr(value, "ClassValue"):
            if id(value) not in seen:
                seen.add(id(value))
                yield value
                pending.append(value.FieldsValue)
        elif isinstance(value, dict):
            pending.extend(value.values())
        elif isinstance(value, (tuple, list)):
            pending.extend(value)


def inspect(path):
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    data = path.read_bytes()
    link = ReadNativeLink(SldprtArchive.from_bytes(data), 0)
    for graph in (link.ConfigValue, link.ResolvedValue):
        state = graph.ReportValue
        if not state["completed"] or state["missing_schemas"] or state["provisional_schemas"]:
            raise ValueError("pinned typed model graph is incomplete")
    roots = link.ResolvedValue.RootsValue
    profile, = (node for node in roots if node is not None and node.ClassValue.NameValue == "moProfileFeature_c")
    p = profile.FieldsValue
    sketch = p["pd_f80"]
    s = sketch.FieldsValue
    region_list = s["f5d8"]
    chains = [row["chain"] for row in p["d5c0"]["f2a8"]]
    return {
        "sha256": sha256(data).hexdigest(),
        "sketch_tail": [region_list.StartOffset, sketch.EndOffset],
        "sketch_object": sketch.IndexValue,
        "region_list_object": region_list.IndexValue,
        "region_type": region_list.ClassValue.NameValue,
        "region_fields": region_list.FieldsValue,
        "managers": {name: s[name] for name in ("nsilhouettes", "f580", "f598", "f588", "f134")},
        "profile_object": profile.IndexValue,
        "chain_objects": [chain.IndexValue for chain in chains],
        "after_chain": chains[-1].EndOffset,
        "profile_caches": {name: p[name] for name in ("ca30", "f3e0", "f3e8")},
        "populated_region_and_trim_objects": sorted(
            (node.ClassValue.NameValue, node.IndexValue) for node in walk(roots)
            if node.ClassValue.NameValue in REGION_TYPES
        ),
    }


def pinned_reader(path):
    reader = Path(path).resolve(strict=True)
    metadata = reader / ".git"
    if metadata.is_file():
        prefix, source = metadata.read_text(encoding="utf-8").strip().split(": ", 1)
        if prefix != "gitdir":
            raise ValueError("unexpected linked checkout git metadata")
        metadata = reader / source
    head = subprocess.check_output(
        ["git", "--no-replace-objects", "--git-dir", str(metadata), "rev-parse", "HEAD"], timeout=15,
    ).decode().strip()
    if head != REVISION:
        raise ValueError("pinned typed reader checkout differs from #121")
    sys.path.insert(0, str(reader / "src"))
    return head


def main():
    head = pinned_reader(sys.argv[1])
    print(json.dumps({"revision": head, "cases": [inspect(Path(path)) for path in sys.argv[2:]]},
                     sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
