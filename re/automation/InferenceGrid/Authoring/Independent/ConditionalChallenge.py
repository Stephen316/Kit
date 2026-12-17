# SPDX-License-Identifier: MIT
"""Reproduce the conditional research projection before proposing a new owner contract."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from QualifiedRead import ROOT, ReadBytes, Require


def conditional(args, baseline, control, missing):
    evidence=json.loads(ReadBytes(ROOT/"re/automation/Acceptance/MeasuredSource/ConditionalCut.json"))
    Require(evidence["baseline"]==baseline and not evidence["held"] and
            evidence["registry_admission"] is False,"wrong conditional baseline")
    script=Path(__file__).with_name("VerifyCuts.py").resolve()
    for path in (script,script.with_name("CutTermination.py")):
        relative=path.relative_to(ROOT).as_posix()
        original=subprocess.check_output(["git","-C",ROOT,"show",evidence["revision"]+":"+relative])
        Require(ReadBytes(path).replace(b"\r\n",b"\n")==original.replace(b"\r\n",b"\n"),"conditional implementation changed")
    with TemporaryDirectory() as work:
        result=Path(work)/"Result.json"
        subprocess.run([sys.executable,"-B",script,"--store",args.store.resolve(strict=True),
            "--baseline",baseline,"--revision",args.revision,"--output",result],cwd=ROOT,check=True)
        raw=ReadBytes(result)
        current=json.loads(raw)
    Require(current["revision"]==args.revision and current["baseline"]==baseline and
            not current["held"] and current["registry_admission"] is False,"conditional replay failed")
    # Compare every result with the measured run while keeping the two Git identities separate.
    reference=dict(current,revision=evidence["revision"])
    encoded=json.dumps(reference,sort_keys=True,allow_nan=False).encode()
    Require(sha256(encoded).hexdigest()==evidence["sha256"],"conditional replay changed")
    selected,=[c for c in current["matched"] if c["case"]==control["source"]]
    through={s["source"] for s in selected["saves"] if s["end_condition"]==1 and s["depth_m"] is None}
    Require(through and through=={m["source"] for m in missing} and
        all(m["field"]=="cut_depth_mm@BlindCut" for m in missing),"unexpected missing cut owner")
    return dict(contract="conditional-cut",registry_admission=False,
        observation="blind requires exact depth, through-all requires absent depth",
        reference_revision=evidence["revision"],reference_sha256=evidence["sha256"],
        replay_revision=args.revision,replay_sha256=sha256(raw).hexdigest(),counts=current["counts"])
