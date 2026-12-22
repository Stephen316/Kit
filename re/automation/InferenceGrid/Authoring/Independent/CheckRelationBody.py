# SPDX-License-Identifier: MIT
"""Reproduce the bounded P04 relation walk; this is not a generic body reader."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from convert.adapters.solidworks.Config.CutConfig import ReadCutConfig
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Archive import ReadTag
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink


def inventory(root):
    sources = {}
    excluded = 0
    reserved = ('single turbo dual overhead cam v8', 'hiddencanaries',
                'hidden-window', 'p05', 'revolve')
    for run in ('/tmp/full2', '/tmp/ladder'):
        documents = json.loads(Path(run + '/Output/Documents.json').read_text())['documents']
        for entry in documents.values():
            source = entry['source']
            if any(item in source.lower() for item in reserved):
                excluded += 1
                continue
            marker = '/workspace/re/'
            if marker not in source:
                raise ValueError('unrecognized source location')
            path = root / 're' / source.split(marker, 1)[1]
            if not path.resolve().is_relative_to((root / 're').resolve()):
                raise ValueError('source escapes worktree')
            sources[(entry['sha256'], path)] = None
    counts, schemas = Counter(), Counter()
    for digest, path in sources:
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError('inventory source hash differs')
        blob = SldprtArchive.from_bytes(raw).require('Contents/Config-0')
        needle = b'moRelation_c'
        position = 0
        found = []
        while (position := blob.find(needle, position)) >= 0:
            if position >= 6:
                try:
                    tag = ReadTag(blob, position - 6)
                    if tag.class_name == 'moRelation_c':
                        found.append(tag.schema)
                except ValueError:
                    pass
            position += len(needle)
        counts['sources scanned'] += 1
        if found:
            counts['sources with candidate class definition'] += 1
            schemas.update(found)
    print('inventory:', dict(counts), 'excluded source entries:', excluded,
          'candidate schemas:', dict(schemas))
    print('definition search does not identify references or prove object boundaries')


def main():
    root = Path(__file__).resolve().parents[5]
    inventory(root)
    ranking = json.loads(Path('/tmp/final/Ranking.json').read_text())
    row = next(r for r in ranking['ranked'] if r['reason'] ==
               'unsupported SOLIDWORKS body class moRelation_c schema 1')
    counts = Counter()
    for digest in row['usable_sources']:
        source = ranking['parts'][digest]['paths'][0]
        marker = '/re/automation/PairedCaptures/P04/'
        if marker not in source:
            raise ValueError('source is outside the disclosed P04 roster')
        path = root / 're/automation/PairedCaptures/P04' / source.split(marker, 1)[1]
        if not path.resolve().is_relative_to((root / 're/automation/PairedCaptures/P04').resolve()):
            raise ValueError('source escapes the disclosed P04 roster')
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError('source hash differs from ranking')
        archive = SldprtArchive.from_bytes(raw)
        blob = archive.require('Contents/Config-0')
        walk = ReadCutConfig(blob, 19000)
        first, second = walk.Equations
        if not (first.Start < first.TextStart < first.TextEnd < first.EndOffset == second.Start
                < second.TextStart < second.TextEnd < second.EndOffset <= walk.RelationEnd):
            raise ValueError('bounded relation intervals do not compose')
        try:
            ReadNativeLink(archive, 0, ReadSource=None)
        except ValueError as exc:
            if str(exc) != row['reason']:
                raise
            counts['typed_hold'] += 1
        else:
            raise ValueError('expected typed reader hold disappeared')
        counts['bounded_cut_walk'] += 1
        print('source', digest, 'relation intervals',
              [(item.Start, item.EndOffset) for item in walk.Equations],
              'manager end', walk.RelationEnd, 'next map', walk.RelationNext)
        if path.name.endswith('baseline-a.SLDPRT'):
            print('baseline relation intervals:', [(q.Start, q.EndOffset) for q in walk.Equations],
                  'manager end:', walk.RelationEnd, 'next map index:', walk.RelationNext)
            name = blob.find(b'moRelation_c', first.Start, first.TextStart)
            if name < 0:
                raise ValueError('baseline relation class definition not found in its header')
            cases = {
                'truncated': blob[:first.EndOffset - 1],
                'corrupt class': blob[:name] + b'X' + blob[name + 1:],
                'wrong schema': blob[:first.Start + 2] + b'\x02\x00' + blob[first.Start + 4:],
            }
            for label, damaged in cases.items():
                try:
                    ReadCutConfig(damaged, 19000)
                except Exception as exc:
                    print(label + ':', type(exc).__name__, str(exc))
                else:
                    raise ValueError(label + ' was accepted by the cut reader')
            counts['baseline_negative_controls'] += 3
    print(dict(counts))
    if counts != {'typed_hold': 11, 'bounded_cut_walk': 11, 'baseline_negative_controls': 3}:
        raise ValueError('unexpected disclosed roster')


if __name__ == '__main__':
    main()
