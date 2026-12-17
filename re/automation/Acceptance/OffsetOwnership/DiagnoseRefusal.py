import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/"re/automation/InferenceGrid/Authoring"))
from OperationFields import Require, Retained
from ReplayRetained import Candidates, Pin, ReadBytes, SourceKey
from RetainedCycle import Publish


def Main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--status",required=True,type=Path)
    parser.add_argument("--reader",required=True,type=Path)
    parser.add_argument("--replay",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    Require(not args.output.exists(),"use an unused diagnostic output")
    original=ReadBytes(args.status)
    report=json.loads(ReadBytes(args.replay/"Report.json"))
    Require(sha256(original).hexdigest()==report["snapshot"] and Pin(args.reader)==report["reader"],"source pins differ")
    sys.path.insert(0,str(args.reader/"src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(args.reader.resolve()/"src"),"wrong SDK checkout")
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ArchiveError
    from convert.adapters.solidworks.Resolved.BossEntry import ReadRectBoss
    import convert.adapters.solidworks.Resolved.RectanglePart as rectangle
    failures=[]
    original_try=rectangle.TryRectBoss
    def Diagnose(cursor,*arguments):
        begin=cursor.Offset
        try:
            return ReadRectBoss(cursor,*arguments)
        except ArchiveError as error:
            failures.append(dict(begin=begin,cursor=cursor.Offset,error=str(error)))
            return None
    groups,_,_=Candidates(json.loads(original),None)
    rows={SourceKey(row):row for group in groups.values() for row in group}
    outcomes=[]
    rectangle.TryRectBoss=Diagnose
    try:
        for case in report["cases"]:
            rejected={sample["source"] for sample in case["samples"] if sample["status"]=="unresolved"}
            if not rejected:
                continue
            def Observe(raw,reopened):
                identity=sha256(raw).hexdigest()
                if identity not in rejected:
                    return {}
                before=len(failures)
                streams=SldprtArchive.from_bytes(raw).streams
                part=rectangle.ReadRectPart(streams["Contents/Config-0"],streams["Contents/Config-0-ResolvedFeatures"],19000,
                                           HeaderData=streams.get("Contents/Config-0-ModelHeader"))
                Require(part.Boss is None and len(failures)>before,"refusal did not reproduce")
                outcomes.append(dict(source=identity,failures=failures[before:]))
                return {}
            Retained(rows[tuple(case["source"])],observer=Observe)
    finally:
        rectangle.TryRectBoss=original_try
    Require(ReadBytes(args.status)==original and Pin(args.reader)==report["reader"],"source pins changed")
    Publish(args.output,dict(snapshot=report["snapshot"],reader=report["reader"],
                            implementation=sha256(ReadBytes(Path(__file__))).hexdigest(),outcomes=outcomes,native_calls=0))


if __name__ == "__main__":
    Main()
