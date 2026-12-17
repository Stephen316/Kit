# SPDX-License-Identifier: MIT
"""Project transferred sketch bindings with the pinned working reader only."""
import json
from pathlib import Path
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
if sys.argv[1:]==["hole_profile"]:
    from SketchHoleProfile import Project
elif sys.argv[1:]==["revolve_rectangle"]:
    from SketchRevolveConstruction import Project
elif sys.argv[1:]==["feature_rectangles"]:
    from SketchFeatureRectangles import Project
elif sys.argv[1:]==["rectangle_geometry"]:
    from SketchRectangleGeometry import Project
elif sys.argv[1:]==["circle_geometry"]:
    from SketchCircleGeometry import Project
elif sys.argv[1:]==["circle"]:
    from SketchCircleProjection import Project
elif sys.argv[1:] in ([],["length"]):
    from SketchLengthProjection import Project
else:
    raise SystemExit("unknown sketch candidate type")

if __name__=="__main__":
    frozen,targets,reader=json.load(sys.stdin)
    results={}
    for pin,target in targets.items():
        try:
            results[pin]=Project(target["path"],pin,frozen["program"],frozen["sha256"],target["build"],reader)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError) as exc:
            results[pin]=dict(status="held",reason=str(exc)[:240],publication=False)
    print(json.dumps(results,allow_nan=False))
