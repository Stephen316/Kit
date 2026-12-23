# SPDX-License-Identifier: MIT
"""Exercise the candidate against one strict source and three damaged copies."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from collections import Counter

from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from SketchExternalRef import STREAM, identify_external_reference


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


REVISION = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'


def scan(runs):
    counts, held = Counter(), Counter()
    seen = set()
    receipts = sources = entities = excluded = 0
    for output in runs:
        for rp in sorted((output / 'Output').glob('*/receipt.json')):
            receipt = json.loads(rp.read_bytes())
            source = receipt.get('source', '')
            low = source.lower()
            if any(v in low for v in ('single turbo dual overhead cam v8', '/p05/', 'p05-', 'revolve', 'hiddencanaries')):
                continue
            docpath = rp.parent / 'document.json'
            if not docpath.exists() or receipt.get('strict') is not True or receipt.get('errors'):
                excluded += 1
                continue
            if receipt.get('revision') != REVISION:
                raise ValueError('reader revision differs')
            rawdoc = docpath.read_bytes()
            if digest(rawdoc) != receipt['document']:
                raise ValueError('invalid document hash')
            if receipt['sha256'] in seen:
                continue
            seen.add(receipt['sha256'])
            receipts += 1
            doc = json.loads(rawdoc)
            found = [(s, e) for s in doc.get('sketches', {}).get('$tuple', [])
                     for e in s['entities']['$tuple'] if e['geometry']['$type'] == 'NativeGeometry']
            if not found:
                continue
            if '/re/' not in source:
                excluded += 1
                continue
            path = Path('re') / source.split('/re/', 1)[1]
            if not path.is_file():
                excluded += 1
                continue
            raw = path.read_bytes()
            if digest(raw) != receipt['sha256'] or doc['source']['sha256'] != receipt['sha256']:
                raise ValueError('source hash differs')
            sources += 1
            for sketch, entity in found:
                semantic = entity['attributes'].get('semantic', '<missing>')
                spans = entity['provenance']['spans']['$tuple']
                results = [identify_external_reference(raw, int(sketch['provenance']['native_id']), span) for span in spans]
                status = 'identified' if sum(r['status'] == 'identified' for r in results) == 1 else 'held'
                counts[semantic + ':' + status] += 1
                entities += 1
                if status == 'held':
                    held[(results[0]['reason'] if results else 'missing span')[:100]] += 1
    print(json.dumps(dict(receipts=receipts, sources_with_native=sources, entities=entities,
                          excluded_or_missing=excluded, counts=dict(counts), held_reasons=dict(held)), sort_keys=True))


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--receipt', type=Path)
    modes.add_argument('--runs', type=Path, nargs='+')
    args = parser.parse_args()
    if args.runs:
        scan(args.runs)
        return
    receipt = json.loads(args.receipt.read_bytes())
    source_name = receipt['source']
    source = Path('re') / source_name.split('/re/', 1)[1] if '/re/' in source_name else Path(source_name)
    raw = source.read_bytes()
    document_raw = (args.receipt.parent / 'document.json').read_bytes()
    if (digest(raw) != receipt['sha256'] or digest(document_raw) != receipt['document']
            or receipt['strict'] is not True or receipt['errors'] or receipt['revision'] != REVISION):
        raise ValueError('strict receipt does not bind source and document')
    document = json.loads(document_raw)
    if document['source']['sha256'] != receipt['sha256']:
        raise ValueError('document source differs')
    positives, controls = [], 0
    for sketch in document['sketches']['$tuple']:
        identity = int(sketch['provenance']['native_id'])
        for entity in sketch['entities']['$tuple']:
            spans = entity['provenance']['spans']['$tuple']
            for span in spans:
                result = identify_external_reference(raw, identity, span)
                if entity['geometry']['$type'] in ('LineGeometry', 'CircleGeometry', 'ArcGeometry'):
                    controls += 1
                    if result['status'] != 'held':
                        raise ValueError('real curve was classified as an external reference')
                elif result['status'] == 'identified':
                    positives.append((identity, span, result))
    if len(positives) != 1 or not controls:
        raise ValueError('expected one external point and real-curve controls')
    identity, span, result = positives[0]
    evidence = result['evidence']
    classes = {c['name']: c for c in evidence['classes']}
    external = classes['sgExtEnt_c']
    component = classes['moCompSketchEntHandle_c']
    handle = classes['sgPointHandle']
    if handle['tag_kind'] != 'classref':
        raise ValueError('sample lacks class reference mutation control')
    archive = SldprtArchive.from_bytes(raw)
    data = archive.require(STREAM)

    def mutate(data_value):
        streams = dict(archive.streams)
        streams[STREAM] = bytes(data_value)
        return BuildSldprt(streams, Template=raw)

    damage = bytearray(data)
    struct.pack_into('<H', damage, handle['tag_offset'], 0xfffe)
    corrupted = identify_external_reference(mutate(damage), identity, span)
    label = evidence['target_name'].encode('utf-16le')
    positions = [i for i in range(external['start'], external['end'] - len(label) + 1)
                 if data[i:i + len(label)] == label]
    if len(positions) != 1:
        raise ValueError('target label is not uniquely bound to external record')
    damage = bytearray(data)
    damage[positions[0]] ^= 1
    wrong_name = identify_external_reference(mutate(damage), identity, span)
    owner = struct.pack('<i', result['target_owner_id'])
    positions = [i for i in range(component['start'], component['end'] - len(owner) + 1)
                 if data[i:i + len(owner)] == owner]
    if len(positions) != 1:
        raise ValueError('target id is not uniquely found inside component')
    damage = bytearray(data)
    struct.pack_into('<i', damage, positions[0], 1000000)
    missing = identify_external_reference(mutate(damage), identity, span)
    if any(v['status'] != 'held' for v in (corrupted, wrong_name, missing)):
        raise ValueError('damaged reference was identified')
    print(json.dumps(dict(source_sha256=receipt['sha256'], positive=result,
                          curve_controls=controls, corrupted_class_reference=corrupted['status'],
                          wrong_target_name=wrong_name['status'], missing_target=missing['status']), sort_keys=True))


if __name__ == '__main__':
    main()
