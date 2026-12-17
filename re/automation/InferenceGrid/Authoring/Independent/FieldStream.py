# SPDX-License-Identifier: MIT
"""Project only archive bytes and the measured build through the pinned worker."""
import base64,json,sys
from pathlib import Path
from hashlib import sha256

root=Path.cwd()/"re/automation"
sys.path[:0]=[str(root/"InferenceGrid/Authoring"),str(root),str(Path(sys.argv[1])/"src")]
worker=sys.argv[2]
if worker=="collision":
    from OperationFields import Decode,Inputs
elif worker in ("learning","diameter"):
    from ExtendFields import Decode
else:
    raise ValueError("unsupported worker")
rule=json.loads(sys.stdin.readline())
for line in sys.stdin:
    source,build,payload=json.loads(line)
    raw=base64.b64decode(payload,validate=True)
    if sha256(raw).hexdigest()!=source:
        raise ValueError("changed source")
    try:
        if worker=="collision":
            fields=Decode(rule["plan"],dict(Inputs(raw),build=build))
            if any(f.get("paired") and f["mirror_delta"]!=rule["delta"] for f in fields.values()):
                raise ValueError("inconsistent ownership")
        else:
            fields=Decode(rule,raw,build)
        result=dict(source=source,fields=fields)
    except (ValueError,KeyError,TypeError) as error:
        result=dict(source=source,held=str(error)[:200])
    print(json.dumps(result,allow_nan=False),flush=True)
