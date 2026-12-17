# SPDX-License-Identifier: MIT
"""Decode mirror bodies and compare exact training archives to native evidence."""
import json
import sqlite3
import sys
from hashlib import sha256
from pathlib import Path

from OperationFields import Require
from ReplayRetained import Candidates, Result, SourceKey
from Records import digest
from VerifyRules import CheckFrozen
from SketchLengthTransfer import Preflight


def Reader(root, revision):
    from ProgressCapture import Worktree
    root = Path(root).resolve(strict=True)
    Worktree(root,revision)
    sys.path.insert(0,str(root/'src'))
    import convert
    Require(Path(convert.__file__).resolve(strict=True).is_relative_to(root/'src'), 'wrong loaded mirror reader')
    return root


def DecodeRaw(source_path, source_sha256, reader_root, reader_revision):
    source = Path(source_path).resolve(strict=True)
    raw = source.read_bytes()
    Require(sha256(raw).hexdigest()==source_sha256, 'mirror working source changed')
    root = Reader(reader_root,reader_revision)
    from InferenceGrid.Authoring.Mirror.Decode import Decode
    value = Decode(raw)
    Require(value == Decode(raw) and value['source'] == source_sha256, 'mirror decoding is unstable')
    Require(source.read_bytes()==raw, 'mirror source changed during decode')
    Reader(root,reader_revision)
    return dict(status='source_only', source=source_sha256, reader_revision=reader_revision,
                fields=value, qualification='not_established', native_acceptance='not_established')


def MatchRetained(source_path, source_sha256, store_path, baseline, build):
    source = Path(source_path).resolve(strict=True)
    raw = source.read_bytes()
    Require(sha256(raw).hexdigest()==source_sha256, 'mirror working source changed')
    store = Path(store_path).absolute()
    Require(store.resolve(strict=True)==store, 'redirected exposure store')
    with sqlite3.connect(store.as_uri()+'?mode=ro',uri=True,isolation_level=None) as db:
        version=db.execute('PRAGMA data_version').fetchone()
        found=db.execute('SELECT payload FROM frozen WHERE identity=?',(baseline,)).fetchone()
        Require(found is not None, 'unknown frozen exposure baseline')
        record=json.loads(found[0])
        Require(digest(record)==baseline, 'frozen exposure baseline changed')
        CheckFrozen(record)
        root=Reader(record['reader'],record['reader_revision'])
        guard=Path(record['supervisor']).parent/'Status.json'
        snapshot=guard.read_bytes()
        Require(sha256(snapshot).hexdigest()==record['pins'][str(guard.resolve(strict=True))], 'native roster changed')
        groups,_,pins=Candidates(json.loads(snapshot),None)
        rows=[row for group in groups.values() for row in group if row[2]['case']['recipe']=='mirror-body']
        possible=[]
        for row in rows:
            captured=Result(row[0]/'Store',row[3]['jobs'][0],'capture.catalogue.solidworks.batch')
            proof=captured['result']['records']['cases'][row[1]]
            if any(item['sha256']==source_sha256 for item in proof['archives'].values()):
                possible.append(row)
        Require(len(possible)<=1, 'source appears in multiple retained controls')
        result=None
        if possible:
            row,=possible
            case=Preflight(db,row)
            matches=[sample for sample in case['samples'] if sample['source']==source_sha256 and sample['raw']==raw]
            Require(len(matches)==1, 'source does not uniquely match native capture')
            sample,=matches
            Require(sample['build']==build, 'mirror native build differs')
            from InferenceGrid.Authoring.Mirror.VerifyRetained import Observe
            compared=Observe(sample['raw'],sample['native'])
            Require(compared['decoded']['source']==source_sha256, 'native comparison source changed')
            result=dict(status='training_native_match',source=source_sha256,build=build,
                        reader_revision=record['reader_revision'],baseline=baseline,
                        control=list(SourceKey(row)),checkpoint=sample['checkpoint'],
                        native_sha256=digest(sample['native']),fields=compared['decoded'],
                        qualification='not_established',native_acceptance='not_established')
        CheckFrozen(record)
        Require(source.read_bytes()==raw and guard.read_bytes()==snapshot and Candidates(json.loads(snapshot),None)[2]==pins
                and db.execute('PRAGMA data_version').fetchone()==version, 'mirror evidence changed during comparison')
        Reader(root,record['reader_revision'])
        if result is None:
            return dict(status='held',source=source_sha256,reason='no matching archive in the eligible retained roster',
                        qualification='not_established',native_acceptance='not_established')
        return result
