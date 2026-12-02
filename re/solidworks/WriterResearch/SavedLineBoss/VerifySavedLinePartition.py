"""Rebuild and independently read a saved ordinary Front line Boss partition."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "AnnularBoss")]
from InspectRegionOwners121 import pinned_reader
from VerifySavedLineResolved import SOURCES, require


def digest(blob):
    return sha256(blob).hexdigest()


def check(source, path):
    from SavedLinePartition import capture_saved_partition, generate_saved_partition
    from SavedLineResolved import generate_saved_resolved
    from convert.Geometry.Parasolid import DecodePartData
    from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
    from convert.adapters.solidworks.Archive.Config.WriteConfigMut import WriteConfigMut
    from convert.adapters.solidworks.Archive.Partition.ReadActiveNodes import ReadActiveNodes
    from convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut import ReadResolvedMut
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Format import KPartitionStream
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    raw = path.read_bytes()
    require(digest(raw) == SOURCES[source], "unexpected discovery control digest")
    archive = SldprtArchive.from_bytes(raw)
    source_link = ReadNativeLink(archive, 0)
    original = archive.require(KPartitionStream)
    recipe = capture_saved_partition(original, source_link)
    config = source_link.ConfigValue
    generated_config_bytes, _ = WriteConfigMut(config.RootValue, 19000, config.HeaderValue)
    config = ReadConfigMut(generated_config_bytes, 19000, config.HeaderValue)
    generated_resolved, resolved = generate_saved_resolved(source_link, config)
    resolved = ReadResolvedMut(generated_resolved, 19000, config.MapValue, resolved.ContextValue)
    linked = replace(source_link, ConfigValue=config, ResolvedValue=resolved)
    require(resolved.RootsValue[-1] is not source_link.ResolvedValue.RootsValue[-1]
            and config.RootValue is not source_link.ConfigValue.RootValue, "the verification must allocate new CAD owners")
    generated, volume, area = generate_saved_partition(linked, recipe)
    readback = capture_saved_partition(generated, linked)
    require(generated == generate_saved_partition(linked, recipe)[0] and generated != original
            and readback == recipe, "generated partition did not independently round-trip its saved owner state")
    retained = [DecodePartData(blob, KPartitionStream) for blob in (original, generated)]
    source_nodes, generated_nodes = [ReadActiveNodes(pair[0].data) for pair in retained]
    kinds = (12, 13, 14, 15, 16, 17, 18, 19, 29, 30, 50)
    topology = [sum(node.KindValue == kind for node in generated_nodes.values()) for kind in kinds]
    require(topology == [sum(node.KindValue == kind for node in source_nodes.values()) for kind in kinds]
            and topology == [1, 2, 7, 7, 15, 30, 10, 2, 10, 15, 7],
            "native and generated boundary topology counts differ")
    return linked, recipe, {
        "generated_bytes": len(generated), "source_sha256": digest(original), "generated_sha256": digest(generated),
        "generated_active_sha256": digest(retained[1][0].data), "generated_delta_sha256": digest(retained[1][1].data),
        "topology_faces_edges_vertices": [7, 15, 10], "volume_mm3": volume, "area_mm2": area,
        "selected_activation": [recipe.marks.selected.mark_id, recipe.marks.activation.mark_id],
        "atom_id": recipe.atom_id, "body_tracking": recipe.body_match,
    }


def refusals(link, state):
    from SavedLinePartition import generate_saved_partition

    def reject(candidate, phrase):
        try:
            generate_saved_partition(link, candidate)
        except ValueError as error:
            require(phrase in str(error), f"unexpected refusal: {error}")
        else:
            raise ValueError("unqualified partition intent unexpectedly generated")

    reject(replace(state, body_match=state.body_match + 1), "actual Boss, configured atom or history")
    reject(replace(state, depth_word=(0.08).hex()), "unchanged profile and driving depth")
    reject(replace(state, faces=(state.faces[0], state.faces[0], *state.faces[2:])), "actual sketch line")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    for source in SOURCES:
        parser.add_argument("--" + source, type=Path, required=True)
    args = parser.parse_args()
    revision = pinned_reader(args.reader)
    tooling = args.reader.resolve() / "re/tooling/sw2026"
    sys.path[:0] = [str(tooling), str(tooling / "serial")]
    results = {source: check(source, getattr(args, source)) for source in SOURCES}
    link, state, first = results["discovery"]
    depth = results["depth"][2]
    warm = results["warm"][2]
    require(isclose(first["volume_mm3"], 9673.9185, abs_tol=1e-8)
            and isclose(depth["volume_mm3"], 15528.4805, abs_tol=1e-8)
            and first["volume_mm3"] == warm["volume_mm3"] and first["body_tracking"] != depth["body_tracking"],
            "depth contrast or warm control did not distinguish semantic body state")
    refusals(link, state)
    print(json.dumps({"revision": revision, "cases": {source: row[2] for source, row in results.items()},
                      "refusals": 3}, sort_keys=True))


if __name__ == "__main__":
    main()
