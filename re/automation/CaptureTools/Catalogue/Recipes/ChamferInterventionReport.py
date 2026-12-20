# SPDX-License-Identifier: MIT
"""Report paired capture observations without qualifying a directional rule."""
import argparse
import hashlib
import json
from pathlib import Path
from CaptureTools.Catalogue.SolidWorks.CheckFixedChamfer import CheckFixedChamfer


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements",nargs=3,type=Path)
    args=parser.parse_args()
    rows=[]
    for path in args.measurements:
        raw=path.read_bytes(); report=json.loads(raw)
        case=report["configured_case"]
        operation=case["options"]["program"]["operation"]
        if case["recipe"] not in ("chamfer-distance-distance","chamfer-distance-study-first","chamfer-distance-study-second"):
            raise ValueError("expected capture-only distance-distance intervention")
        pair=operation.get("study_distances_mm",[3,2])
        if pair!=[3,2] and operation.get("capture_only") is not True:
            raise ValueError("missing capture-only marker")
        if pair not in ([3,2],[4,2],[3,1]):
            raise ValueError("unexpected intervention pair")
        observation=report["observations"]["baseline"]
        CheckFixedChamfer(case,observation)
        reopened=report["observations"]["reopened_files"]
        if len(reopened)<2:
            raise ValueError("capture must include both reopened baseline saves")
        for reading in reopened.values():
            CheckFixedChamfer(case,reading)
        chamfer=observation["chamfer"]
        rows.append(dict(input_mm=pair,native_index_mm=[chamfer["distance1_m"]*1000,chamfer["distance2_m"]*1000],
                         vertices_mm=observation["result_body"]["vertices_mm"],flipped=chamfer["flipped"],
                         reopened={name:dict(native_index_mm=[reading["chamfer"]["distance1_m"]*1000,reading["chamfer"]["distance2_m"]*1000],vertices_mm=reading["result_body"]["vertices_mm"],flipped=reading["chamfer"]["flipped"]) for name,reading in reopened.items()},
                         measurement_sha256=hashlib.sha256(raw).hexdigest(),measurement_path=str(path)))
    if sorted(row["input_mm"] for row in rows)!=sorted([[3,2],[4,2],[3,1]]):
        raise ValueError("intervention roster must contain all three distinct pairs")
    json.dump(dict(status="capture_only_unqualified",rows=rows),__import__("sys").stdout,indent=2,sort_keys=True,allow_nan=False)
    print()


if __name__=="__main__":
    main()
