# SPDX-License-Identifier: MIT
"""Select exposed P03 controls for a retained P04 boss comparison."""
import json
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from BlindDepthLearning import Observe
from ExtrusionDimensions import Dimensions
from MeasuredBossDepth import ProjectMeasured
from MeasuredSource import FrozenSource
from OperationFields import ReadBytes, Require
from ReplayRetained import Candidates, SourceKey
from VerifyRules import CheckFrozen


def ProjectAutomatic(path, source_pin, store_path, baseline, build):
    from convert import open_document
    path = Path(path).absolute()
    raw = ReadBytes(path)
    Require(sha256(raw).hexdigest() == source_pin, "working source changed")
    store = Path(store_path).absolute()
    Require(store.resolve(strict=True) == store, "redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version = db.execute("PRAGMA data_version").fetchone()
        record,row,case,sample = FrozenSource(SimpleNamespace(source=path,baseline=baseline),db)
        Require(case["case"]["recipe"] == "P04" and sample["raw"] == raw and sample["build"] == build,
                "working source is not a measured P04 on this build")
        doc = open_document(raw,source_format="solidworks.sldprt",strict=True,
                            include_brep=False,include_tessellation=False)
        native = [f for f in sample["native"]["feature_tree"] if f["type"] == "Extrusion" and f.get("operation")]
        Require(len(native) == 1, "ambiguous native boss")
        owners = [s for s in doc.feature_timeline if s.name == native[0]["name"]
                  and s.attributes.get("native_type") == "Extrusion"]
        Require(len(owners) == 1, "ambiguous decoded boss")
        owner = owners[0]
        shape = [owner.attributes.get(k) for k in ("family_code","schema_code","operation_code","termination_code")]
        dimensions = Dimensions(raw,owner)
        Require(shape[0] == 320 and shape[1] is not None and shape[2:] == [0,0]
                and set(dimensions) == {"depth_mm"}, "unsupported measured boss shape")
        shape.append(["depth_mm"])
        guard = Path(record["supervisor"]).parent / "Status.json"
        guard_raw = ReadBytes(guard)
        Require(sha256(guard_raw).hexdigest() == record["pins"][str(guard.resolve())], "native roster changed")
        groups,_,_ = Candidates(json.loads(guard_raw),None)
        exposed = {r[0] for r in db.execute("SELECT DISTINCT token FROM exposure")}
        seen = set(case["tokens"])
        rows = sorted((r for group in groups.values() for r in group if r[2]["case"]["recipe"] == "P03"),
                      key=lambda r: tuple(SourceKey(r)))
        controls, depths, held = [], set(), []
        for control in rows:
            try:
                observed = Observe(control,build)
                tokens = set(observed["tokens"])
                Require(tokens.issubset(exposed) and seen.isdisjoint(tokens), "control evidence is unexposed or overlapping")
                values = {o["depth_m"] for o in observed["observations"] if o["shape"] == shape}
                if not values or (controls and len(depths) < 2 and not values.difference(depths)):
                    continue
                controls.append(control)
                seen.update(tokens)
                depths.update(values)
                if len(controls) >= 2 and len(depths) >= 2:
                    break
            except (ValueError,TypeError,KeyError,OSError) as exc:
                held.append(str(exc)[:160])
        Require(len(controls) >= 2 and len(depths) >= 2, "no disjoint exposed same-shape varied controls")
        CheckFrozen(record)
        Require(ReadBytes(guard) == guard_raw and db.execute("PRAGMA data_version").fetchone() == version,
                "control roster changed during selection")
    result = ProjectMeasured(path,source_pin,store,baseline,controls,build)
    Require(ReadBytes(guard) == guard_raw, "control roster changed during comparison")
    result["selection"] = dict(controls=len(controls), varied_depths=sorted(depths),
                               skipped=len(held), native_roster_sha256=sha256(guard_raw).hexdigest())
    return result


def ProjectBatch(targets, store_path, baseline, build):
    Require(isinstance(targets,dict), "working targets must map source pins to paths")
    results = {}
    for source_pin,path in sorted(targets.items()):
        try:
            results[source_pin] = ProjectAutomatic(path,source_pin,store_path,baseline,build)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error) as error:
            results[source_pin] = dict(status="held",source=source_pin,reason=str(error)[:240],
                                       publication=False,native_acceptance="not_established")
    return dict(status="comparison_only",results=results,publication=False)
