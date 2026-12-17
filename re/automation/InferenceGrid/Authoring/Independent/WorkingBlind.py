# SPDX-License-Identifier: MIT
"""Drive a single frozen blind-depth experiment through its bounded stages."""
from pathlib import Path
from BlindCycle import Run
from ProgressCapture import Read
from ReplayRetained import SourceKey
from OperationFields import Require


def ProcessBlind(spec,batch,registry):
    blind=batch["extrusions"]["blind"]
    pair=blind.get("next_pair",{})
    if pair.get("status")!="prepared":
        return
    profile=spec.get("blind_owner",{"capture_budget":0})
    prepared=pair["owner_requests"]
    try:
        frozen=Read(Path(pair["path"]),pair["sha256"])
        Require(prepared["freeze"]==frozen["freeze_sha256"],"different blind control freeze")
        row=None
        if profile["capture_budget"]:
            from QualifiedRead import Candidates
            config=Path(profile["config"]).resolve(strict=True)
            Read(config,profile["sha256"])
            state=Read(config.parent/"Status.json",prepared["snapshot"])
            groups,_,_=Candidates(state,None)
            row,=[r for group in groups.values() for r in group if r[2]["case"]["recipe"]=="P03"
                  and list(SourceKey(r))==frozen["source"]]
        targets={f["source"]:f["working_path"] for e in batch["experiments"].values()
                 for f in e["findings"] if "working_path" in f}
        stages=[]
        for _ in range(4):
            result=Run(profile,prepared,row,registry,targets)
            if result["status"]!="progress":
                blind["cycle"]=dict(result,stages=stages)
                for pin,owners in result.get("targets",{}).items():
                    for item in batch["extrusions"]["targets"].get(pin,[]):
                        matching=[v for v in owners if v["owner"]==item.get("owner")]
                        if len(matching)==1:
                            item["blind_candidate"]=matching[0]
                return
            Require(result["stage"] not in stages,"unchanged blind experiment stage")
            stages.append(result["stage"])
        raise ValueError("blind experiment exhausted its four-stage limit")
    except (ValueError,TypeError,KeyError,OSError,RuntimeError) as exc:
        blind["cycle"]=dict(status="held",reason=str(exc)[:240])
