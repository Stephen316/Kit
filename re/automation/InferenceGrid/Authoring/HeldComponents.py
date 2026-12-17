# SPDX-License-Identifier: MIT
"""Recover verified component bindings while keeping an incomplete assembly held."""
import json,sys
from pathlib import Path
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
from PartReads import Pair,Hash,Require,digest,ReadBytes

def verify(request):
    root=Path.cwd()
    sys.path.insert(0,str(root/"src"))
    output=Path(request["output"])
    spec=request["spec"]
    path=output/"Parts.json"
    raw=ReadBytes(path)
    index=json.loads(raw)
    Require(index["config"]==request["config"] and index["status"]=="settled"
        and index["sdk"]==request["sdk"],"part roster differs from held assembly")
    result={}
    for d in request["definitions"]:
        source=d["source"]
        if not source or d["kind"]!="PART":continue
        row=index["entries"].get(source)
        if not row or row.get("state")!="research":
            result[d["id"]]=dict(state="held",reason="no paired part")
            continue
        asset=request["assets"][source]
        token=digest(dict(asset=asset,revision=spec["revision"],manifest=spec["manifest_sha256"]))
        Require(row["token"]==token,"changed standalone token")
        folder=output/("Part-"+token)
        proof=Pair(folder,spec,request["corpus"],asset,index["sdk"])
        Require(proof==row["result"],"changed paired component")
        data=ReadBytes(folder/"First"/"document.json",64*1024*1024)
        Require(sha256(data).hexdigest()==proof["document"],"part changed during configuration check")
        configs=json.loads(data)["configurations"]["$tuple"]
        active=[c for c in configs if c["active"]]
        if len(active)!=1 or active[0]["name"]!=d["configuration"]:
            result[d["id"]]=dict(state="held",reason="no unique matching active configuration")
            continue
        result[d["id"]]=dict(state="paired",source=source,configuration=d["configuration"],
            relative_path=str((folder/"First"/"document.json").relative_to(output)),**proof)
    Require(Hash(path)==sha256(raw).hexdigest(),"part roster changed")
    return result

if __name__=="__main__":
    print(json.dumps(verify(json.load(sys.stdin)),sort_keys=True,allow_nan=False))
