import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'re/automation/InferenceGrid/Authoring'))
from OperationFields import Require, Retained
from ReplayRetained import Candidates, Pin, ReadBytes, SourceKey
from RetainedCycle import Publish


def Main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--status',required=True,type=Path)
    parser.add_argument('--reader',required=True,type=Path)
    parser.add_argument('--previous',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    original=ReadBytes(args.status)
    fields=ReadBytes(args.status.parent/'FieldCycle.json')
    previous_raw=ReadBytes(args.previous)
    previous=json.loads(previous_raw)
    Require(sha256(original).hexdigest()==previous['snapshot'], 'snapshot differs from original 580 roster')
    Require(sha256(fields).hexdigest()==previous['field_cycle'], 'field cycle differs')
    revision=Pin(args.reader)
    sys.path.insert(0,str(args.reader/'src'))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(args.reader.resolve()/'src'),'wrong SDK checkout')
    from convert import open_document
    from TraceDepth import TraceDepth
    paths=[Path(__file__),Path(__file__).with_name('TraceDepth.py'),
           ROOT/'re/automation/InferenceGrid/Authoring/OperationFields.py',
           ROOT/'re/automation/InferenceGrid/Authoring/ReplayRetained.py']
    implementations={str(p.relative_to(ROOT)):sha256(ReadBytes(p)).hexdigest() for p in paths}
    requested={tuple(c['source']) for c in previous['cases']}
    Require(len(requested)==58 and sum(len(c['samples']) for c in previous['cases'])==580,'incomplete original roster')
    groups,_,pins=Candidates(json.loads(original),requested)
    rows={SourceKey(r):r for group in groups.values() for r in group}
    results=[]
    for index,prior in enumerate(previous['cases']):
        def Observe(raw,reopened):
            source=sha256(raw).hexdigest()
            Require(source in {s['source'] for s in prior['samples']},'unexpected source')
            trace=TraceDepth(raw)
            Require(trace==TraceDepth(raw),'nondeterministic typed depth')
            boss=trace['boss']
            doc=open_document(raw,source_format='solidworks.sldprt',strict=True,
                              include_brep=False,include_tessellation=False)
            feature,=[f for f in doc.feature_timeline if f.name==boss['name']=='RecipeFeature']
            span,=[s for s in feature.provenance.spans if s.record_kind=='feature-record'
                   and s.stream=='Contents/Config-0-ResolvedFeatures']
            Require((boss['offset'],boss['end'])==(span.offset,span.offset+span.length),'feature ownership differs')
            native,=[f for f in reopened['feature_tree'] if f['name']==feature.name]
            Require(not native['suppressed'] and not native['error_code'] and not native['warning'],'unreliable native feature')
            truth=native['operation']
            Require(boss['depth_display']['dimension']['metres']==truth['depth1_m'],'native depth differs')
            Require(boss['start_display']['dimension']['metres']==truth['offset_m'],'native offset differs')
            Require(boss['start_reversed'] is truth['offset_reverse'],'native reversal differs')
            for display in trace['displays']:
                Require(display['copies'][1]==display['parameter']['metres'],'exact saved cache differs')
            return dict(status='verified',trace=trace,expected=truth,
                        native=dict(body_count=reopened['body_count'],volume_mm3=reopened['volume_mm3'],
                                    center_of_mass_mm=reopened['center_of_mass_mm']))
        samples=Retained(rows[tuple(prior['source'])],observer=Observe)
        Require({s['source'] for s in samples}=={s['source'] for s in prior['samples']},'incomplete case roster')
        result=dict(source=prior['source'],samples=samples,
                    phase='discovery' if any(s['status']=='unresolved' for s in prior['samples']) else 'independent')
        results.append(result)
        Publish(args.output/f'{index}.json',result)
        print(json.dumps(dict(case=index,verified=len(samples))),flush=True)
    Require(ReadBytes(args.status)==original and ReadBytes(args.status.parent/'FieldCycle.json')==fields,'source changed')
    for entry in json.loads(original)['cohorts']:
        path=Path(entry['run'])/'CatalogueResult.json'
        if path.parent.name in pins:
            Require(sha256(ReadBytes(path)).hexdigest()==pins[path.parent.name],'retained roster changed')
    Require(Pin(args.reader)==revision,'reader changed')
    Require(all(sha256(ReadBytes(ROOT/name)).hexdigest()==value for name,value in implementations.items()),'implementation changed')
    samples=[s for c in results for s in c['samples']]
    Require(len(samples)==580 and len({s['source'] for s in samples})==580,'duplicate or missing archives')
    Require(len({s['checkpoint'] for s in samples})==58,'checkpoint roster differs')
    report=dict(snapshot=previous['snapshot'],field_cycle=previous['field_cycle'],reader=revision,
                previous_sha256=sha256(previous_raw).hexdigest(),implementations=implementations,
                counts=dict(Counter(s['status'] for s in samples)),cases=results,
                native_calls=0,native_acceptance='not_established')
    Publish(args.output/'Report.json',report)


if __name__=='__main__':
    Main()
