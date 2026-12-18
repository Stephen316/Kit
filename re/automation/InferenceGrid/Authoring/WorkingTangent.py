# SPDX-License-Identifier: MIT
"""Plan one shared tangent challenge per working batch without claiming captures."""
import json
from pathlib import Path
import subprocess
import sys


def Attach(learning, reader, documents, run, save, digest):
    targets = []
    for doc in documents.values():
        for switch in doc.get("tangent_switches", ()):
            if doc["strict"] and switch["status"] == "provisional_tangent_propagation":
                targets.append([doc["source"], doc["sha256"], doc["document"], switch])
    if not targets:
        return None
    try:
        payload = [learning["radius_owner"], learning["store"], learning["baseline"], reader, targets]
        proc = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve())],
                              input=json.dumps(payload).encode(), capture_output=True, timeout=180)
        if proc.returncode:
            raise ValueError(proc.stderr.decode(errors="replace")[-450:])
        plan = json.loads(proc.stdout)
        if plan["capture_authorized"] is not False or plan["registry_admission"] is not False:
            raise ValueError("unexpected tangent authority")
        path = run / "TangentChallenge.json"
        save(path, plan)
        return dict(status=plan["status"], artifact=path.name, sha256=digest(path),
                    owners=len(targets), controls=len(plan["controls"]), capture_authorized=False)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        return dict(status="held", reason=str(exc), capture_authorized=False)


def Compile(profile, store, baseline, reader, targets):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here / "Independent"), str(here), str(here.parents[1])]
    from ProgressCapture import Worktree
    sdk = Path(reader["root"]).resolve(strict=True)
    Worktree(sdk, reader["revision"])
    sys.path.insert(0, str(sdk / "src"))
    from FilletTangentPropagation import Project, PlanChallenge
    owners = []
    for source, pin, doc, switch in targets:
        actual = Project(source, pin, switch["owner_id"])
        if actual != switch or actual["status"] != "provisional_tangent_propagation":
            raise ValueError("fillet evidence changed before planning")
        owners.append(dict(source=pin, document=doc, owner=switch["owner_id"],
                           observed=actual["fields"]["tangent_propagation"]["value"]))
    plan = PlanChallenge(profile, Path(store) / "Exposure.sqlite3", baseline)
    for owner in owners:
        owner["counterexamples"] = [c["normalized_sha256"] for c in plan["controls"]
                                    if c["pending_request"] and c["prediction"] != owner["observed"]]
    Worktree(sdk, reader["revision"])
    return dict(plan, owners=owners, reader=reader)


def Fixture(learning,challenge,run):
    try:
        process=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"fixture"],
                               input=json.dumps([learning,challenge,str(run)]).encode(),
                               capture_output=True)
        if process.returncode:
            raise ValueError(process.stderr.decode(errors="replace")[-350:])
        return json.loads(process.stdout)
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        return dict(status="held",reason=str(error),capture_authorized=False)


if __name__=="__main__":
    if sys.argv[1:]==["fixture"]:
        here=Path(__file__).resolve().parent
        sys.path[:0]=[str(here/"Independent"),str(here),str(here.parents[1])]
        learning,challenge,run=json.load(sys.stdin)
        variant=learning.get("tangent_fixture_variant","smooth")
        if variant=="sharp_exit":
            from WorkingTangentBoundary import Attach as Prepare
        elif variant=="smooth":
            from WorkingTangentFixture import Attach as Prepare
        else:
            raise ValueError("unknown tangent fixture variant")
        result=Prepare(learning,challenge,Path(run),dispatch=learning.get("tangent_owner",{}).get("automatic") is True)
        if result is not None:
            result["variant"]=variant
    else:
        result=Compile(*json.load(sys.stdin))
    print(json.dumps(result,allow_nan=False))
