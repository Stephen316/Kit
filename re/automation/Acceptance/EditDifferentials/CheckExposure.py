# SPDX-License-Identifier: MIT
"""Compile disjoint challenges, replay plans and check the persistent exposure boundary."""
import json
from contextlib import closing
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[4]
automation = root/"re/automation"
author = automation/"InferenceGrid/Authoring"
gate = author/"Independent"
sys.path[:0] = [str(gate),str(author),str(automation)]

from CaseEvidence import ControlTokens, CaseToken
from ExposureStore import ExposureStore
from PlanChallenges import choose
from InferenceGrid.FeatureCatalogue import ReadCatalogue
from InferenceGrid.RecipeDiscovery.GenerateRecipes import GenerateRecipes


def check(directory):
    revision = subprocess.check_output(["git","rev-parse","HEAD"], cwd=root, text=True).strip()
    catalogue = ReadCatalogue(root/"re/solidworks/PlannerCatalog/Sources/FeaturePlan.json",None)
    samples = {}
    while True:
        page = GenerateRecipes(catalogue, revision, "qualification", GridValue="baseline", Seen=set(samples))
        assert samples.keys().isdisjoint(page["samples"])
        samples.update(page["samples"])
        if not page["remaining"]:
            break
        assert page["samples"]
    recipes = {"draft-neutral","scale-body","move-body","fillet-constant","chamfer-angle-distance","shell"}
    (directory/"AuthoringPlan.json").write_text(json.dumps(dict(mode="qualification")))
    used, cases = set(), []
    for entry in samples.values():
        item = entry["selection"]
        if item["case"]["recipe"] in recipes:
            batch = choose((directory,None,item),used)
            assert len(batch) == 2
            cases.extend(batch)
    assert {c["selection"]["case"]["recipe"] for c in cases} == recipes
    assert len(cases)==12
    hashes = json.loads(subprocess.check_output(
        [sys.executable,"-I","-B",gate/"ReplayChallenges.py"],cwd=root,
        input=json.dumps(dict(revision=revision,cases=cases)).encode()))
    assert len(set(hashes))==12
    path = directory/"Exposure.sqlite3"
    pairs = []
    for item in cases:
        case = item["selection"]["case"]
        options = {k:v for k,v in case["options"].items() if k!="program"}
        for kind in ("edits","variants"):
            for state in case["options"]["program"][kind]:
                other = dict(recipe=case["recipe"],parameters=state["parameters"],
                             options=state.get("options",options))
                pairs.append((case,other))
    with closing(ExposureStore(path)) as db:
        exposures = {}
        for i,(case,other) in enumerate(pairs):
            exposures[str(i)] = sorted(ControlTokens(case))
            exposures["reverse"+str(i)] = [CaseToken(other)]
        db.Freeze(dict(control_exposure_version=2),exposures)
    with closing(ExposureStore(path)) as db:
        for i,(case,other) in enumerate(pairs):
            assert db.Reserve(str(i),[CaseToken(other)],"probe")==[CaseToken(other)]
            assert CaseToken(other) in db.Reserve("reverse"+str(i),ControlTokens(case),"probe")
        assert not db.Reserve("fresh",ControlTokens(cases[0]["selection"]["case"]),"probe")
    assert len(pairs)>=24
    print("disjoint plans",len(hashes),"overlap refusals",len(pairs)*2)


if __name__=="__main__":
    with TemporaryDirectory() as work:
        check(Path(work))
