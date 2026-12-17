# SPDX-License-Identifier: MIT
import sys,json
from pathlib import Path
root=Path.cwd()/'re/automation'
sys.path[:0]=[str(root),str(root/'InferenceGrid/Authoring')]
def Require(ok,message):
    if not ok: raise ValueError(message)
from Records import digest
from tempfile import TemporaryDirectory
def Replay(requests):
    from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
    from InferenceGrid.FeatureCatalogue import ReadCatalogue
    catalogue=ReadCatalogue(Path("re/solidworks/PlannerCatalog/Sources/FeaturePlan.json"),None)
    results=[]
    with TemporaryDirectory() as work:
        path=Path(work)/"Case.json"
        for item in requests["cases"]:
            path.write_text(json.dumps(dict(schema_version=1,cases=[item["override"]])),encoding="utf-8")
            plan=BuildAuthorPlan({"solidworks":catalogue},requests["revision"],path,item["mode"])
            Require(plan["samples"]=={item["identity"]:item["selection"]},"capture plan mismatch")
            results.append(digest(plan))
    return results


print(json.dumps(Replay(json.load(sys.stdin))))
