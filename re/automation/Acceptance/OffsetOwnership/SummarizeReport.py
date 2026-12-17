import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def Main():
    parser = argparse.ArgumentParser()
    parser.add_argument("replay",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    raw = (args.replay/"Report.json").read_bytes()
    report = json.loads(raw)
    cases = report["cases"]
    assert cases[0]["phase"]=="discovery" and all(c["phase"]=="independent" for c in cases[1:])
    assert len({tuple(c["source"]) for c in cases})==len(cases)
    samples = [s for c in cases for s in c["samples"]]
    independent = [s for c in cases[1:] for s in c["samples"]]
    assert len({s["source"] for s in samples})==len(samples)
    assert len({s["checkpoint"] for s in samples})==len(cases)
    verified = [s for s in samples if s["status"]=="verified"]
    controls,positions=Counter(),Counter()
    for sample in verified:
        typed=sample["typed_owner"]
        assert typed["owner"]=="moFromEndSpec_c" and typed["member"]=="f20"
        assert typed["encoding"]=="i32le" and typed["width"]==4 and typed["raw_type"]==5
        assert typed["value"] in (0,1) and bool(typed["value"]) is sample["expected"]["offset_reverse"]
        assert sample["feature"]["offset"] <= typed["parameter_offset"] < typed["offset"]
        assert typed["offset"]+4 <= sample["feature"]["offset"]+sample["feature"]["length"]
        controls[str((bool(typed["value"]),sample["expected"]["reverse_direction"]))]+=1
        positions[typed["offset"]]+=1
    assert controls[str((False,False))] and controls[str((True,True))] and controls[str((False,True))]
    missing=[dict(offset_reverse=flag,reverse_direction=direction)
             for flag in (False,True) for direction in (False,True)
             if not controls[str((flag,direction))]]
    evidence=dict(task="A08b-AutoResolve-OffsetOwnership",snapshot=report["snapshot"],
        field_cycle=report["field_cycle"],reader=report["reader"],implementations=report["implementations"],
        report_sha256=sha256(raw).hexdigest(),summarizer_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        cases=len(cases),files=len(samples),counts=dict(Counter(s["status"] for s in samples)),
        independent_cases=len(cases)-1,independent_counts=dict(Counter(s["status"] for s in independent)),
        controls=dict(controls),distinct_absolute_positions=len(positions),missing_controls=missing,
        unresolved=[dict(source=s["source"],checkpoint=s["checkpoint"],file=s["file"],reason=s["reason"])
                    for s in samples if s["status"]!="verified"],
        native_calls=0,native_acceptance="not_established")
    args.output.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({key:value for key,value in evidence.items()
                     if key not in ("implementations","unresolved")}))


if __name__ == "__main__":
    Main()
