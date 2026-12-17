import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path


def Main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('report',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    raw=args.report.read_bytes()
    report=json.loads(raw)
    samples=[s for c in report['cases'] for s in c['samples']]
    discovery=[s for c in report['cases'] if c['phase']=='discovery' for s in c['samples']]
    independent=[s for c in report['cases'] if c['phase']=='independent' for s in c['samples']]
    assert len(samples)==580 and len(discovery)==10 and len(independent)==570
    assert all(s['status']=='verified' for s in samples)
    displays=[d for s in samples for d in s['trace']['displays']]
    nonexact=[d for d in displays if d['copies'][0]!=d['parameter']['metres']]
    for display in nonexact:
        points=display['reference']['points_metres']
        normal=display['reference']['vectors'][:3]
        active=[i for i in range(3) if normal[i]!=0]
        assert len(active)==1 and abs(normal[active[0]])==1
        axis=active[0]
        start,end=points[axis],points[axis+3]
        signed=normal[axis]*display['parameter']['metres']
        assert end==start+signed or start==end-signed
        assert all(points[i]==points[i+3] for i in range(3) if i!=axis)
        assert display['copies'][0]==abs(end-start)
        assert (end-start)*normal[axis]>0
    refused,=[s for s in samples if s['source']=='a4f45fe99d0352cd046550db97b2156a92579f5eedb8accb01b123fd77a4e38b']
    evidence=dict(task='A08b-AutoResolve-DepthCache',reader=report['reader'],
                  snapshot=report['snapshot'],field_cycle=report['field_cycle'],
                  previous_sha256=report['previous_sha256'],report_sha256=sha256(raw).hexdigest(),
                  implementations=report['implementations'],
                  summarizer_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  cases=len(report['cases']),files=len(samples),verified=len(samples),
                  discovery_files=len(discovery),independent_files=len(independent),
                  displays=len(displays),nonexact_caches=len(nonexact),
                  ulps=dict(Counter(str((d['copies'][0]-d['parameter']['metres'])/math.ulp(d['parameter']['metres'])) for d in displays)),
                  previously_refused=refused,native_calls=0,native_acceptance='not_established')
    args.output.write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in evidence.items() if k not in ('implementations','previously_refused')}))


if __name__=='__main__':
    Main()
