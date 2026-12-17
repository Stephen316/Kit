# SPDX-License-Identifier: MIT
"""Run the pinned field supervisor on retained archives and reconcile every request."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from QualifiedRead import Candidates, CaseEvidence, CheckFrozen, Clean, LoadProof, Pin, ReadBytes, Require, ROOT, digest
from CaseEvidence import CompareNative

def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for name in ('store','validation','output','supervisor'):
        parser.add_argument('--'+name,required=True,type=Path)
    for name in ('baseline','validation-sha256','supervisor-revision','revision'):
        parser.add_argument('--'+name,required=True)
    parser.add_argument('--all-saves',action='store_true')
    args=parser.parse_args()
    supervisor=args.supervisor.resolve(strict=True)
    out=args.output.absolute()
    store=args.store.resolve(strict=True)
    validation=args.validation.resolve(strict=True)
    Clean(ROOT,args.revision)
    Clean(supervisor,args.supervisor_revision)
    raw=ReadBytes(validation)
    Require(sha256(raw).hexdigest()==args.validation_sha256,'changed validation')
    report=json.loads(raw)
    slots=sorted(report['qualified'])
    Require(slots and report['baseline']==args.baseline and set(slots).isdisjoint(report['held']),'invalid qualification')
    dbpath=store/'Exposure.sqlite3'
    Require(dbpath.resolve(strict=True)==dbpath,'redirected store')
    with closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,isolation_level=None)) as db:
        def check():
            for slot in slots:
                record=LoadProof(db,args.baseline,slot)
                Require(record['registry']['rules'][slot]['rule']==report['qualified'][slot]['rule'],'changed rule')
            Require(set(record['registry']['rules'])==set(slots)|set(report['held']),'partial registry')
            CheckFrozen(record)
            return record
        record=check()
        sys.path.insert(0,str(Path(record['reader'])/'src'))
        frozen=ReadBytes(Path(record['supervisor']).parent/'Status.json')
        groups,_,_=Candidates(json.loads(frozen),None)
        out.mkdir()
        (out/'Status.json').write_bytes(frozen)
        specs=[]
        expected=[]
        seen=set()
        for slot in slots:
            worker=record['registry']['rules'][slot]['worker']
            rows=[r for group in groups.values() for r in group if r[2]['case']['recipe']==slot.removeprefix('switch/')]
            Require(rows,'missing training roster for '+slot)
            for row in rows if args.all_saves else rows[:1]:
                case=CaseEvidence(row)
                for sample in case['samples'] if args.all_saves else case['samples'][-1:]:
                    key=sample['source']
                    Require((slot,key) not in seen,'duplicate input')
                    seen.add((slot,key))
                    path=out/(key+'.SLDPRT')
                    if not path.exists():
                        path.write_bytes(sample['raw'])
                    Require(sha256(ReadBytes(path)).hexdigest()==key,'source mismatch')
                    specs.append(dict(source=str(path),source_sha256=key,root=str(ROOT),revision=args.revision,
                        store=str(store),baseline=args.baseline,validation=str(validation),validation_sha256=args.validation_sha256))
                    expected.append((slot,worker,sample['build'],sample['native']))
        cfg=dict(output=str(out),revision=args.supervisor_revision,snapshot=sha256(frozen).hexdigest(),workers={},field_reads=specs)
        config=out/'Config.json'
        config.write_bytes(json.dumps(cfg).encode())
        script=supervisor/'re/automation/InferenceGrid/Authoring/SuperviseResearch.py'
        subprocess.run([sys.executable,'-B',script,config],cwd=supervisor,check=True)
        state=json.loads(ReadBytes(out/'Supervisor.json'))
        Require(state['status']=='settled' and state['config']==digest(cfg) and state['snapshot']==cfg['snapshot'],'unsettled run')
        results=[]
        held=[]
        for i,(slot,worker,build,native) in enumerate(expected):
            spec=specs[i]
            w=state['workers']['qualified_read_'+str(i)]
            if w['state']!='research':
                held.append(dict(slot=slot,source=spec['source_sha256'],reason=w['summary']))
                continue
            token=digest(dict(spec=spec,proof=args.validation_sha256,supervisor=digest(cfg)))
            path=out/('Field-'+token+'.json')
            data=ReadBytes(path)
            Require(w['token']==token and w['detail']==str(path) and sha256(data).hexdigest()==w['sha256'],'changed receipt')
            value=json.loads(data)
            Require(value['slot']==slot and value['source']==spec['source_sha256'] and value['build']==build
                and value['measured_source']['native']==digest(native) and value['independent_cases']>=2
                and value['validation_sha256']==args.validation_sha256 and value['revision']==args.revision
                and value['portable_complete'] is False,'unexpected field owner')
            fields=CompareNative(worker,value['fields'],native)
            results.append(dict(slot=slot,source=value['source'],receipt=w['sha256'],fields=fields,build=build))
        Clean(ROOT,args.revision)
        Clean(supervisor,args.supervisor_revision)
        Require(check()==record and ReadBytes(validation)==raw and json.loads(ReadBytes(config))==cfg,'changed roster')
        summary=dict(revision=args.revision,supervisor=args.supervisor_revision,baseline=args.baseline,
            validation_sha256=args.validation_sha256,config=state['config'],all_saves=args.all_saves,
            requested=len(specs),matched=results,held=held,unqualified=sorted(report['held']),
            portable_complete=False,native_acceptance='not_established')
        with (out/'Coverage.json').open('x',encoding='utf-8') as f:
            json.dump(summary,f,indent=2)
        return 3 if held or report['held'] else 0

if __name__=='__main__':
    sys.exit(main())
