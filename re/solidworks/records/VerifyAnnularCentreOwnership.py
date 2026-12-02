import argparse
from copy import copy
from hashlib import sha256
import json
from pathlib import Path
import sys

from VerifyConcentricSketchOwnership import CASES, pinned, require

READER = "9e622542ab662366a47eb45f7b4761c2e5682694"
CONFIG = "Contents/Config-0"
RESOLVED = CONFIG + "-ResolvedFeatures"
D19 = "re/solidworks/v2026/corpus/curves-discovery/D19Annulus.SLDPRT"
D19_SHA256 = "2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439"


def object_class(value, name):
    require(getattr(value, "cls", None) == name, f"expected {name}")
    return value


def handle_slot(handle):
    fields = object_class(handle, "sgPointHandle").f
    require(fields["f1c"] == -1 and fields["f08"] == 0, "point handle is outside the unblocked local sketch")
    return fields["f18"] if fields["idx"] == 0x777F else fields["idx"]


def span(value):
    return {"archive_object": value.index, "span": [value.pos, value.end]}


def centre_owner(config, roots, sketch):
    points = sketch["points"]
    arcs = [row["arc"] for row in sketch["arcs"]]
    centres = {arc["fdc_s"] for arc in arcs if arc["fdc_s"] != 0xFFFF}
    require(len(arcs) == 2 and len(centres) == 1, "expected the shared centre of two local arcs")
    (centre_slot,) = centres
    center = points[centre_slot]
    require(center["kind"] == 0 and center["point"]["ext"] is None
            and center["point"]["fec"] == 2 and center["point"]["f20"] == 1,
            "expected one local centre with two arc owner uses and one constraint")
    centre_id = [centre_slot, center["point"]["f0c"]]
    xy = [center["point"]["pos"][axis] * 1000 for axis in ("x", "y")]
    dims = sketch["dims"]
    require(not dims["log_g3"] and len(dims["log_g1"]) + len(dims["log_g2"]) == 1,
            "unexpected logical constraint roster")
    fixed = bool(dims["log_g1"])
    (row,) = dims["log_g1"] if fixed else dims["log_g2"]
    logical = row["d"]
    require(logical["f68"] == logical["f54"] == 0 and logical["f28"] is None
            and logical["f50"] == -1, "expected a live unparameterized logical relation")
    if fixed:
        require(logical["f80"] == 17 and handle_slot(logical["h1"]) == centre_slot
                and len(points) == 3 and all(point["kind"] == 0 for point in points),
                "fixed point must be the actual shared centre")
        return {"relation": 17, "centre_id": centre_id, "centre_mm": xy,
                "operand_handles": [span(logical["h1"])]}

    slots = [handle_slot(logical[name]) for name in ("h1", "h2")]
    require(len(points) == 4 and len(set(slots)) == 2 and centre_slot in slots
            and logical["f80"] == 9 and all(logical[name] is None for name in ("ext1", "ext2", "ext3")),
            "coincidence must reach the actual centre and a distinct local proxy")
    (proxy_slot,) = set(slots) - {centre_slot}
    proxy = points[proxy_slot]
    require(proxy["kind"] == 1 and proxy["point"]["f20"] == 1 and proxy["point"]["fe4"] == 6,
            "coincidence peer must be the typed external proxy")
    exterior = object_class(proxy["point"]["ext"], "sgExtEnt_c")
    wrapper = object_class(exterior["f08"], "moSketchExtRef_w")
    component = object_class(wrapper["f58"], "moCompSketchEntHandle_c")
    local = object_class(component["f58"], "moUnitComponent_c")
    require(local["owner"] is config and local["has_ext"] == 0 and component["f100"] == 1,
            "Origin proxy belongs to a foreign part")
    ghost = config["fd90"]
    matches = [item["o"] for item in ghost["objects"] if item["o"]["f08"] == component["f20"]]
    require(ghost["n"] == len(ghost["objects"]) and len(matches) == 1 and matches[0]["f0c"] == 20,
            "Origin proxy lacks its local sketch-point ghost owner")
    feature = component["ff0"]["f00"]
    targets = [root for root in roots if root.get("f08") == feature]
    require(len(targets) == 1 and targets[0].cls == "moOriginProfileFeature_c",
            "Origin proxy points at a different feature")
    origin = targets[0]
    origin_point = handle_slot(component["f0f8"])
    origin_rows = object_class(origin["pd_f80"], "sgSketch")["points"]
    require(0 <= origin_point < len(origin_rows), "Origin proxy point slot is outside the referenced sketch")
    datum = origin_rows[origin_point]["point"]
    require(datum["fe4"] == 1 and datum["ext"] is None and
            datum["pos"] == center["point"]["pos"] == proxy["point"]["pos"],
            "Origin proxy, native datum, and actual centre disagree")
    ids_by_slot = {centre_slot: centre_id, proxy_slot: [proxy_slot, proxy["point"]["f0c"]]}
    return {
        "relation": 9, "operands": [ids_by_slot[slot] for slot in slots],
        "centre_id": centre_id, "centre_mm": xy,
        "origin_feature": feature, "origin_point": origin_point, "ghost_id": component["f20"],
        "component_feature_time": component["ff0"]["f08"],
        "component_owner": span(component), "origin_owner": span(origin),
        "operand_handles": [span(logical[name]) for name in ("h1", "h2")],
    }


def typed_source(path, data):
    from Classes import registry
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from defs.ConfigPart import load_config
    from defs.ResolvedCore import load_resolved

    archive = SldprtArchive.from_bytes(data, path)
    rules = registry()
    cfg, reader = load_config(archive.require(CONFIG), rules, 19000, archive=archive, name=CONFIG)
    resolved, _ = load_resolved(archive.require(RESOLVED), rules, 19000, archive=archive,
                                name=RESOLVED, seed=reader.map_state())
    require(not cfg.tail and not resolved.tail, "typed source graph has trailing bytes")
    (part,) = cfg.roots
    object_class(part, "moPart_c")
    (profile,) = (root for root in resolved.roots if root.cls == "moProfileFeature_c")
    (boss,) = (root for root in resolved.roots if root.cls == "moExtrusion_c")
    (parent,) = boss["f60"]["list"]["items"]
    require(parent["o"] is profile, "terminal Boss depends on a foreign profile")
    return part, resolved.roots, object_class(profile["pd_f80"], "sgSketch")


def negative_controls(part, roots, sketch):
    component = sketch["points"][3]["point"]["ext"]["f08"]["f58"]
    local = component["f58"]
    target = component["ff0"]
    point = component["f0f8"]
    alternatives = (
        ("foreign local part", local.f, "owner", copy(part), "foreign part"),
        ("non-Origin feature", target, "f00", roots[-1]["f08"], "different feature"),
        ("unrelated ghost", component.f, "f20", -1, "ghost owner"),
        ("foreign point slot", point.f, "idx", 1, "outside the referenced sketch"),
    )
    results = []
    for label, fields, name, changed, expected in alternatives:
        original = fields[name]
        fields[name] = changed
        try:
            centre_owner(part, roots, sketch)
        except ValueError as error:
            require(expected in str(error), f"{label} failed at the wrong owner")
            results.append(label)
        else:
            raise ValueError(f"{label} was accepted as an Origin relationship")
        finally:
            fields[name] = original
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--native-root", type=Path, required=True)
    args = parser.parse_args()
    reader = args.reader.resolve()
    import subprocess
    require(subprocess.check_output(["git", "-C", str(reader), "rev-parse", "HEAD"], text=True).strip() == READER,
            "reader revision differs")
    sys.path[:0] = [str(reader / "re/tooling/sw2026/serial"), str(reader / "src")]
    import convert
    require(Path(convert.__file__).resolve().is_relative_to(reader / "src"),
            "inherited Python path did not load the pinned research SDK")
    d19 = reader / D19
    cases = {"D19": centre_owner(*typed_source(d19, pinned(d19, D19_SHA256)))}
    require(cases["D19"]["relation"] == 17 and cases["D19"]["centre_id"] == [0, 2],
            "D19 does not retain its fixed shared centre")
    for label, case in CASES.items():
        case_root = args.native_root / f"Concentric{label}Dd53f8a7Checked"
        base = case_root / "Capture"
        witness = json.loads(pinned(case_root / "VerifiedNativeWitness.json", case["witness"]))
        receipt = json.loads(pinned(base / "concentric-reopen.json", case["reopen"]))
        require(witness["receipts"]["concentric-reopen.json"] == case["reopen"],
                "reopen receipt does not match the verified witness")
        sketch = receipt["reopened"]["final-restored.SLDPRT"]["as_opened"]["sketches"][0]
        (relation,) = (item for item in sketch["relations"] if item["type"] in (9, 17))
        observed = [item["id"] for item in relation["entities"]]
        rows = {}
        for name in ("baseline.SLDPRT", "final-restored.SLDPRT"):
            archive = base / name
            require(witness["archives"][name]["sha256"] == case[name],
                    "saved archive hash differs from the verified witness")
            source = typed_source(archive, pinned(archive, case[name]))
            proof = centre_owner(*source)
            require(proof["relation"] == relation["type"]
                    and proof.get("operands", [proof["centre_id"]]) == observed,
                    "saved centre operands differ from the licensed fresh reopen")
            require(tuple(proof["centre_mm"]) == case["centre"], "saved centre position differs from intent")
            if label == "Discovery":
                proof["foreign_owner_controls"] = negative_controls(*source)
            rows[name] = {"sha256": case[name], **proof}
        cases[label] = rows
    wire = json.dumps({"reader": READER, "cases": cases}, sort_keys=True, separators=(",", ":"), allow_nan=False)
    print(json.dumps({"sha256": sha256((wire + "\n").encode()).hexdigest(), "result": json.loads(wire)}, sort_keys=True))


if __name__ == "__main__":
    main()
