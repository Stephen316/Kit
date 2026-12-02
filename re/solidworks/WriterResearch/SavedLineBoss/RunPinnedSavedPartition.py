"""Generate a warm partition for an independently built ordinary saved-part candidate."""

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "AnnularBoss")]
from InspectRegionOwners121 import pinned_reader

SCHEMA = "kit.research.saved-line-boss-partition.v1"


def digest(blob):
    return sha256(blob).hexdigest()


def prepare_backend(root):
    reader = root.resolve(strict=True)
    revision = pinned_reader(reader)
    subprocess.run(["git", "-C", str(reader), "diff", "--quiet", revision, "--",
                    "src", "re/tooling/sw2026"], check=True, timeout=35)
    tooling = reader / "re/tooling/sw2026"
    sys.path[:0] = [str(tooling), str(tooling / "serial")]
    return revision


def generate_packet(source, core, revision):
    from SavedLinePartition import capture_saved_partition, generate_saved_partition
    from convert.Geometry.Parasolid import DecodePartData
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Format import KPartitionStream
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    original = SldprtArchive.from_bytes(source)
    candidate = SldprtArchive.from_bytes(core)
    if KPartitionStream not in original.streams or KPartitionStream in candidate.streams:
        raise ValueError("expected an active source partition and a generated core without an active partition")
    source_link = ReadNativeLink(original, 0)
    generated_link = ReadNativeLink(candidate, 0)
    for link in (source_link, generated_link):
        for owner in (link.ConfigValue, link.ResolvedValue):
            report = owner.ReportValue
            if not report["completed"] or report["missing_schemas"] or report["provisional_schemas"]:
                raise ValueError("saved line Boss partition requires complete typed core ownership")
    state = capture_saved_partition(original.require(KPartitionStream), source_link)
    payload, volume, area = generate_saved_partition(generated_link, state)
    if capture_saved_partition(payload, generated_link) != state:
        raise ValueError("generated warm partition did not preserve the checked source tracking state")
    active, delta = DecodePartData(payload, KPartitionStream)
    return {
        "schema": SCHEMA, "backend_revision": revision,
        "source_sha256": digest(source), "generated_core_sha256": digest(core),
        "stream": KPartitionStream, "bytes": len(payload), "sha256": digest(payload),
        "active_sha256": digest(active.data), "delta_sha256": digest(delta.data),
        "selected_mark": state.marks.selected.mark_id, "activation_mark": state.marks.activation.mark_id,
        "feature_id": state.feature_id, "atom_id": state.atom_id, "body_match": state.body_match,
        "face_count": len(state.faces), "volume_mm3": volume, "area_mm2": area,
        "member_base64": b64encode(payload).decode("ascii"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--generated-core", type=Path, required=True)
    args = parser.parse_args()
    try:
        source = args.source.resolve(strict=True)
        candidate = args.generated_core.resolve(strict=True)
        if source == candidate:
            raise ValueError("the vendor source and separately generated core must be distinct files")
        revision = prepare_backend(args.reader)
        result = generate_packet(source.read_bytes(), candidate.read_bytes(), revision)
    except (ValueError, KeyError, TypeError, OSError, ImportError, subprocess.SubprocessError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
