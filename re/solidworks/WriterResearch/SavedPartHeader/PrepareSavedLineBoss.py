"""Regenerate the ordinary saved line Boss for offline controlled verification."""

from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "SavedLineBoss"), str(HERE.parents[3] / "src")]

from SavedLineResolved import proven_depth
from convert import open_document
from SavedPartState import capture_saved_part_state, emit_saved_part_members
from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from convert.adapters.solidworks.Container.Format import KPartitionStream
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink


def build_saved_core(source):
    archive = SldprtArchive.FromBytes(source)
    model = ReadNativeLink(archive, 0, ReadSource=True)
    state = capture_saved_part_state(archive, model)
    generated = emit_saved_part_members(state)
    core = BuildSldprt(generated.streams, FormatVersion=4)
    reopened_archive = SldprtArchive.FromBytes(core)
    reopened = ReadNativeLink(reopened_archive, 0, ReadSource=True)
    if (reopened.ConfigValue.MapValue.CounterValue != model.ConfigValue.MapValue.CounterValue
            or reopened.ResolvedValue.MapValue.CounterValue != model.ResolvedValue.MapValue.CounterValue
            or proven_depth(reopened).hex() != proven_depth(model).hex()):
        raise ValueError("the regenerated saved core did not retain the linked model identity and driving depth")
    return core, tuple(sorted(set(archive.streams) - set(reopened_archive.streams)))


BACKEND = "9e622542ab662366a47eb45f7b4761c2e5682694"
OFFLINE_CACHE_MEMBERS = frozenset(("Contents/Config-0-LWDATA", "Contents/DisplayLists", "Preview", "PreviewPNG"))


def compose_with_partition(core, packet, source_sha):
    archive = SldprtArchive.FromBytes(core)
    partition = b64decode(packet["member_base64"], validate=True)
    identity = (packet["source_sha256"], packet["generated_core_sha256"], packet["backend_revision"], packet["stream"])
    expected = (source_sha, sha256(core).hexdigest(), BACKEND, KPartitionStream)
    if (identity != expected or KPartitionStream in archive.streams or len(partition) != packet["bytes"]
            or sha256(partition).hexdigest() != packet["sha256"]):
        raise ValueError("the separately generated partition does not own this source and rebuilt archive")
    output = BuildSldprt({**archive.streams, KPartitionStream: partition}, FormatVersion=4)
    verified = open_document(output, strict=True)
    (body,) = verified.bodies
    (driver,) = verified.parameters
    if (verified.brep is None or body.topology.face_count != packet["face_count"] or body.topology.volume is None
            or not verified.sketches[0].closed_profile_entity_ids
            or driver.name != "D1" or abs(body.topology.volume - packet["volume_mm3"]) > 1e-8):
        raise ValueError("the installed reader did not bind the generated partition to its actual saved Boss")
    return output


def regenerate_partition(reader, source, core, folder):
    script = HERE.parent / "SavedLineBoss/RunPinnedSavedPartition.py"
    with TemporaryDirectory(prefix="SavedLineBoss-", dir=folder) as temp:
        path = Path(temp) / "Core.sldprt"
        path.write_bytes(core)
        result = subprocess.run([sys.executable, "-I", "-B", str(script), "--reader", str(reader),
            "--source", str(source), "--generated-core", str(path)], capture_output=True,
            encoding="utf-8", timeout=120)
    if result.returncode:
        raise ValueError(f"the pinned offline partition generator failed: {result.stderr.strip()}")
    return json.loads(result.stdout)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--source-sha256", required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reader", type=Path)
    mode.add_argument("--omit-derived-cache-for-witness", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    original = args.source.read_bytes()
    if sha256(original).hexdigest() != args.source_sha256:
        parser.error("the disclosed input does not match the caller-pinned source")
    payload, missing = build_saved_core(original)
    if args.reader or args.omit_derived_cache_for_witness:
        if KPartitionStream not in missing or set(missing) - {KPartitionStream} != OFFLINE_CACHE_MEMBERS:
            raise ValueError("the saved source requires archive owners outside the scoped serializer")
        if sha256(payload).hexdigest() == args.source_sha256:
            raise ValueError("the candidate must be independently regenerated rather than returned from source")
    if args.reader is not None:
        packet = regenerate_partition(args.reader, args.source, payload, args.output.parent)
        payload = compose_with_partition(payload, packet, args.source_sha256)
        missing = tuple(name for name in missing if name != KPartitionStream)
        if sha256(payload).hexdigest() == args.source_sha256:
            raise ValueError("the candidate must be independently regenerated rather than returned from source")
    with args.output.open("xb") as target:
        target.write(payload)
    qualification = "core_only"
    if args.reader:
        qualification = "await_native_measurement"
    elif args.omit_derived_cache_for_witness:
        qualification = "await_native_cache_omission_measurement"
    print(json.dumps({"qualification": qualification,
                      "sha256": sha256(payload).hexdigest(), "source_sha256": args.source_sha256,
                      "missing_streams": missing, "bytes": len(payload)}, sort_keys=True))


if __name__ == "__main__":
    main()
