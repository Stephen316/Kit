"""Verify exact regenerated saved ResolvedFeatures against disclosed A12b controls."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "AnnularBoss")]
from InspectRegionOwners121 import pinned_reader

SOURCES = {
    "discovery": "c979ed48249f02a254578bc31ab04365fca5bc61264325af7673406f0b12f246",
    "depth": "49b9afe5366d6af21dd848f7bcb68cb81d01a6f7f2b2a1dc404778c66db3467e",
    "warm": "aed6df2efb84e04cf9104742742c8845f054f890376f52ecd8ede26890a56445",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(blob):
    return sha256(blob).hexdigest()


def check(source, path):
    from SavedLineResolved import generate_saved_resolved, proven_depth
    from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
    from convert.adapters.solidworks.Archive.Config.WriteConfigMut import WriteConfigMut
    from convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut import ReadResolvedMut
    from convert.adapters.solidworks.Archive.Resolved.WriteResolMut import WriteResolMut
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    raw = path.read_bytes()
    require(digest(raw) == SOURCES[source], "unexpected discovery control digest")
    archive = SldprtArchive.from_bytes(raw)
    link = ReadNativeLink(archive, 0)
    config = link.ConfigValue
    generated_config_bytes, _ = WriteConfigMut(config.RootValue, 19000, config.HeaderValue)
    require(generated_config_bytes == archive.require(link.ConfigName), "generated config differs on this control")
    generated_config = ReadConfigMut(generated_config_bytes, 19000, config.HeaderValue)
    require(generated_config.RootValue is not config.RootValue, "the verification must allocate distinct config owners")
    payload, graph = generate_saved_resolved(link, generated_config, writer=WriteResolMut)
    require(payload == generate_saved_resolved(link, generated_config, writer=WriteResolMut)[0]
            and payload == archive.require(link.StreamName), "typed resolved fields did not regenerate exactly")
    resolved = ReadResolvedMut(payload, 19000, generated_config.MapValue, graph.ContextValue)
    depth = proven_depth(replace(link, ConfigValue=generated_config, ResolvedValue=resolved))
    require(graph.MapBase == resolved.MapBase and graph.MapValue.CounterValue == resolved.MapValue.CounterValue
            and resolved.MapValue.CounterValue == link.ResolvedValue.MapValue.CounterValue
            and depth.hex() == proven_depth(link).hex(),
            "regenerated graph lost its current configured body, driving depth, or inherited map")
    return link, generated_config, {"resolved_sha256": digest(payload), "bytes": len(payload),
                                    "maps": [resolved.MapBase, resolved.MapValue.CounterValue], "depth_m": depth.hex()}


def refusals(link, config):
    from SavedLineResolved import generate_saved_resolved

    def reject(call, phrase):
        try:
            call()
        except ValueError as error:
            require(phrase in str(error), f"unexpected refusal: {error}")
        else:
            raise ValueError("unqualified resolved state unexpectedly generated")

    graph = link.ResolvedValue
    profile, boss = graph.RootsValue[-2:]
    wrong_roots = replace(graph, RootsValue=(*graph.RootsValue[:-2], boss, profile))
    reject(lambda: generate_saved_resolved(replace(link, ResolvedValue=wrong_roots), config),
           "one ordinary Front straight-line Boss")
    extra = {**graph.ExtraFields, "unclassified": b"not a resolved record"}
    reject(lambda: generate_saved_resolved(replace(link, ResolvedValue=replace(graph, ExtraFields=extra)), config),
           "opaque or unclassified typed value")
    atom = boss.FieldsValue["f528"]["items"][0]["o"]
    copied = next(entry.EntryValue for entry in config.MapValue.EntriesValue if entry.IndexValue == atom.IndexValue)
    copied.FieldsValue["f140"] += 1
    try:
        reject(lambda: generate_saved_resolved(link, config), "configuration node identity differs")
    finally:
        copied.FieldsValue["f140"] -= 1
    report = {**graph.ReportValue, "native_byte_fields": ()}
    reject(lambda: generate_saved_resolved(replace(link, ResolvedValue=replace(graph, ReportValue=report)), config),
           "unclassified or mismatched packed field")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    for source in SOURCES:
        parser.add_argument("--" + source, type=Path, required=True)
    args = parser.parse_args()
    revision = pinned_reader(args.reader)
    cases = {source: check(source, getattr(args, source)) for source in SOURCES}
    link, config, no_op = cases["discovery"]
    require(no_op["depth_m"] != cases["depth"][2]["depth_m"]
            and no_op["resolved_sha256"] != cases["depth"][2]["resolved_sha256"]
            and no_op["depth_m"] == cases["warm"][2]["depth_m"],
            "known driving-depth edit or independent warm route did not distinguish intended data")
    refusals(link, config)
    print(json.dumps({"revision": revision, "cases": {source: row[2] for source, row in cases.items()},
                      "refusals": 4}, sort_keys=True))


if __name__ == "__main__":
    main()
