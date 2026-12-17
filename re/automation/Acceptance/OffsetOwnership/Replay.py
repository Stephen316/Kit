import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT / "re/automation/InferenceGrid/Authoring"))

from OperationFields import Require, Retained
from ReadOffsetOwner import ReadOffsetOwner
from ReplayRetained import Candidates, Pin, ReadBytes, SourceKey
from RetainedCycle import Publish


def Main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--status",required=True,type=Path)
    parser.add_argument("--reader",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    original = ReadBytes(args.status)
    fields = ReadBytes(args.status.parent / "FieldCycle.json")
    revision = Pin(args.reader)
    sys.path.insert(0,str(args.reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(args.reader.resolve()/"src"),"wrong SDK checkout")
    from convert import open_document
    groups,_,sources = Candidates(json.loads(original),None)
    rows = [row for group in groups.values() for row in group
            if row[2]["case"]["recipe"] == "extrude-offset-start"]
    Require(len(rows)>=4,"insufficient independent retained cases")
    implementations = {str(path.relative_to(ROOT)):sha256(ReadBytes(path)).hexdigest()
                       for path in [Path(__file__), ROOT/"re/automation/InferenceGrid/Authoring/ReadOffsetOwner.py",
                                    ROOT/"re/automation/InferenceGrid/Authoring/OperationFields.py",
                                    ROOT/"re/automation/InferenceGrid/Authoring/ReplayRetained.py"]}
    results=[]
    for index,row in enumerate(rows):
        def Observe(raw,reopened):
            doc = open_document(raw,source_format="solidworks.sldprt",strict=True,
                                include_brep=False,include_tessellation=False)
            feature, = [f for f in doc.feature_timeline if f.name == "RecipeFeature"]
            span, = [s for s in feature.provenance.spans
                     if s.record_kind == "feature-record" and s.stream == "Contents/Config-0-ResolvedFeatures"]
            native, = [f for f in reopened["feature_tree"] if f["name"] == feature.name]
            Require(not native["suppressed"] and not native["error_code"] and not native["warning"],"unreliable operation")
            truth = native["operation"]
            typed = ReadOffsetOwner(raw,feature.name,span)
            Require(typed == ReadOffsetOwner(raw,feature.name,span),"nondeterministic typed owner")
            if typed is not None:
                Require(bool(typed["value"]) is truth["offset_reverse"],"typed start direction refuted")
                Require(abs(typed["parameter_metres"]-truth["offset_m"])<1e-12,"typed start distance refuted")
            return dict(status="verified" if typed is not None else "unresolved",
                        reason=None if typed is not None else "complete_typed_rectangle_boss_unavailable",
                        typed_owner=typed, expected=dict(offset_reverse=truth["offset_reverse"],
                        reverse_direction=truth["reverse_direction"],offset_m=truth["offset_m"]),
                        feature=dict(offset=span.offset,length=span.length),
                        complete_conversion="not_established")
        samples = Retained(row,observer=Observe)
        result = dict(source=list(SourceKey(row)),phase="discovery" if index==0 else "independent",
                      samples=samples)
        results.append(result)
        Publish(args.output/(str(index)+".json"),result)
        print(json.dumps(dict(case=index,counts=dict(Counter(s["status"] for s in samples)))),flush=True)
    Require(ReadBytes(args.status)==original,"snapshot changed")
    Require(ReadBytes(args.status.parent/"FieldCycle.json")==fields,"field cycle changed")
    for run in json.loads(original)["cohorts"]:
        path=Path(run["run"])/"CatalogueResult.json"
        if path.parent.name in sources:
            Require(sha256(ReadBytes(path)).hexdigest()==sources[path.parent.name],"retained roster changed")
    Require(Pin(args.reader)==revision,"SDK changed")
    Require(all(sha256(ReadBytes(ROOT/name)).hexdigest()==value for name,value in implementations.items()),"implementation changed")
    samples=[s for r in results for s in r["samples"]]
    Require(len({s["source"] for s in samples})==len(samples),"duplicate source")
    Require(len({s["checkpoint"] for s in samples})==len(rows),"duplicate checkpoint")
    report=dict(snapshot=sha256(original).hexdigest(),field_cycle=sha256(fields).hexdigest(),reader=revision,
                implementations=implementations,counts=dict(Counter(s["status"] for s in samples)),
                cases=results,native_acceptance="not_established",native_calls=0)
    Publish(args.output/"Report.json",report)


if __name__ == "__main__":
    Main()
