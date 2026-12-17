# SPDX-License-Identifier: MIT
"""Compare a retained boss depth with same-shape exposed P03 controls."""
import math
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from BlindBuildAttestation import Attest
from BlindDepthLearning import Observe
from MeasuredSource import FrozenSource, Measured
from OperationFields import ReadBytes, Require
from VerifyRules import CheckFrozen
from Records import digest


def ProjectMeasured(path, source_pin, store_path, baseline, controls, build):
    from convert import open_document
    path = Path(path).absolute()
    raw = ReadBytes(path)
    Require(sha256(raw).hexdigest() == source_pin, "working source changed")
    store = Path(store_path).absolute()
    Require(store.resolve(strict=True) == store, "redirected exposure store")
    attestation = Attest(path,source_pin,store,baseline)
    Require(attestation["build"] == build, "working source build differs from controls")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version = db.execute("PRAGMA data_version").fetchone()
        record,row,case,sample = FrozenSource(SimpleNamespace(source=path,baseline=baseline),db)
        Require(case["case"]["recipe"] == "P04" and sample["source"] == source_pin
                and sample["raw"] == raw and sample["build"] == build, "not the retained P04 source")
        doc = open_document(raw,source_format="solidworks.sldprt",strict=True,
                            include_brep=False,include_tessellation=False)
        native = [f for f in sample["native"]["feature_tree"] if f["type"] == "Extrusion" and f.get("operation")]
        Require(len(native) == 1, "ambiguous native boss")
        feature = native[0]
        op = feature["operation"]
        Require(not any(feature[k] for k in ("suppressed","error_code","warning"))
                and op.get("end_condition") == 0 and op.get("both_directions") is False
                and op.get("reverse_direction") is False, "native boss is not plain blind")
        owners = [s for s in doc.feature_timeline if s.name == feature["name"]
                  and s.attributes.get("native_type") == "Extrusion"]
        Require(len(owners) == 1, "ambiguous decoded boss")
        owner = owners[0]
        signature = [owner.attributes.get(k) for k in ("family_code","schema_code","operation_code","termination_code")]
        Require(signature[0] == 320 and signature[1] is not None and signature[2:] == [0,0], "unsupported boss family")
        from ExtrusionDimensions import Dimensions
        scalars = Dimensions(raw,owner)
        Require(set(scalars) == {"depth_mm"}, "unsupported owner scalar name")
        dims = [d for d in feature["dimensions"] if d["name"] == "depth_mm"]
        depth = op.get("depth_m")
        Require(len(dims) == 1 and dims[0]["driven_state"] == 2 and type(depth) in (int,float)
                and math.isfinite(depth) and depth > 0 and math.isclose(scalars["depth_mm"]["value"],depth,rel_tol=1e-11,abs_tol=1e-13)
                and math.isclose(dims[0]["system_value"],depth,rel_tol=1e-11,abs_tol=1e-13), "source depth mismatch")
        shape = signature + [["depth_mm"]]
        exposed = {r[0] for r in db.execute("SELECT DISTINCT token FROM exposure")}
        seen = set(case["tokens"])
        comparisons = []
        for control in controls:
            evidence = Observe(control,build)
            tokens = set(evidence["tokens"])
            Require(tokens.issubset(exposed) and seen.isdisjoint(tokens), "control evidence is unexposed or overlapping")
            seen.update(tokens)
            matches = [o for o in evidence["observations"] if o["shape"] == shape]
            if matches:
                comparisons.append(dict(source=evidence["source"], observations=matches))
        depths = {o["depth_m"] for c in comparisons for o in c["observations"]}
        Require(len(comparisons) >= 2 and len(depths) >= 2, "insufficient same-shape varied P03 controls")
        current,saved = Measured(row,source_pin,sample["checkpoint"])
        Require(current["tokens"] == case["tokens"] and saved == sample and ReadBytes(path) == raw,
                "working source evidence changed")
        CheckFrozen(record)
        Require(db.execute("PRAGMA data_version").fetchone() == version, "exposure changed during comparison")
        return dict(status="native_field_match", source=source_pin, owner=owner.id, owner_name=owner.name,
                    shape=shape, field="depth_m", scalar_name="depth_mm", scalar=scalars["depth_mm"],
                    stream="Contents/Config-0-ResolvedFeatures", unit="m",
                    native_depth_m=depth, build=build, checkpoint=sample["checkpoint"],
                    native=digest(sample["native"]), controls=comparisons,
                    publication=False, native_acceptance="not_established")

