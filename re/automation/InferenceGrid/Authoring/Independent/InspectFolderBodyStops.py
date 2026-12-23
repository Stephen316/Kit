# SPDX-License-Identifier: MIT
"""Replay disclosed typed stops without changing the pinned reader or admitting a layout."""
import gzip
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys

import TypedStops

ROOT = Path(__file__).resolve().parents[5]
READER = Path('/tmp/reader753')
PIN = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'
SOURCES = {
    'formation': ['458891cff51315da08f718348e33a013b4a69dba791dc8fb36657c9e2380acde'],
    'comparison': ['55e5a9840cc78a1d4b3ac4b8de3f37540695494e4d7a0edfb3cd3a2a876e2ac6'],
    'checks': [
        'e1e291f19325f85dcf31b883b549e6efa51eeab95af3113293ba7ef89f71c7cb',
        '244f3efdd1ebf6dba21646644a0495833ab51eb82c54ffa45b41f9be4e605893',
        '7c7bfc741a4e3ebe57503a42fa1b63b351e65b2e48f1f07e3e77e4344463e803',
        'c44e86a7e1c09e2a3d0c330ed2bc807361c1ccb57853e1626d3bb9f6fe417958',
    ],
    'imported': [
        '302c8e9b608e513a714ef3139c5f4fcc4e8033fedf4718b6591f4a2aff80a357',
        'fa1b84b7cd9e8860d549c599fdb536c6de965e3ec7b4ed5f53706cb57c743d33',
    ],
    'property': ['1c1bc718661b88a119bc3ac041f97d56cf5b4a06e290e1ac1afc79d423e42d23'],
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in (*SOURCES, 'all'):
        raise SystemExit('usage: InspectFolderBodyStops.py formation|comparison|checks|imported|property|all')
    if subprocess.check_output(['git', '-C', str(READER), 'rev-parse', 'HEAD'], text=True).strip() != PIN:
        raise ValueError('reader revision mismatch')
    if subprocess.check_output(['git', '-C', str(READER), 'status', '--porcelain'], text=True, env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'}).strip():
        raise ValueError('reader checkout is modified')
    sys.path.insert(0, str(READER / 'src'))
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
    from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
    from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
    from convert.adapters.solidworks.Archive.Config.MakeLinkContext import MakeLinkContext
    from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedLayouts import KSavedLayouts, KSavedAuxTypes, KSavedVirtuals
    resolved = importlib.import_module('convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut')
    tags = importlib.import_module('convert.adapters.solidworks.Archive.Reading.ReadGraphNode')
    original_context, original_body, original_tag = resolved.MakeResolvedCtx, resolved.ReadBodyMut, tags.ReadNodeTagMut
    roster_path = ROOT / 're/automation/Acceptance/TypedStops/Roster.json.gz'
    with gzip.open(roster_path, 'rt') as f:
        roster = json.load(f)['sources']
    reserved = TypedStops.reservations()
    names = list(SOURCES) if sys.argv[1] == 'all' else [sys.argv[1]]
    for group in names:
        for digest in SOURCES[group]:
            # The comparison control is cited in the source record but not in the replay roster.
            path = ROOT / ('re/solidworks/v2026/corpus/ladder/L1_boss.SLDPRT' if group == 'comparison' else roster[digest]['paths'][0])
            if TypedStops.excluded(path, reserved) or TypedStops.excluded(path.resolve(), reserved) or digest in reserved['hashes']:
                raise ValueError('reserved path or hash')
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError('source hash mismatch: ' + str(path))
            archive = SldprtArchive.from_bytes(raw)
            version = ContainerMo(archive.streams)
            if version != 19000 or archive.format_version != 4:
                raise ValueError('unexpected source format')
            print('\nSOURCE', group, path.relative_to(ROOT), digest, flush=True)
            try:
                manager = ReadCmgrMut(archive.require('Contents/CMgr'), version)
            except Exception as error:
                details = TypedStops.traceback_details(error, archive.require('Contents/CMgr'))
                counts = []
                tb = error.__traceback__
                while tb:
                    if tb.tb_frame.f_code.co_name == 'ReadArrayMut':
                        loc = tb.tb_frame.f_locals
                        counts.append((loc['RuleValue'].NameValue, loc['CountValue'], loc.get('Index')))
                    tb = tb.tb_next
                print('CMGR', details['offset'], details['message'], 'active arrays', counts, flush=True)
                if group != 'property' or details['offset'] != 1690 or details['message'] != 'unsupported SOLIDWORKS body schema moCustomProperty' or ('items', 2, 0) not in counts:
                    raise ValueError('unexpected manager stop')
                continue
            if group == 'property':
                raise ValueError('property manager unexpectedly completed')
            if group == 'comparison':
                properties = manager.RootValue.FieldsValue['f360'].FieldsValue['fb68']
                print('CMGR complete', len(archive.require('Contents/CMgr')), 'property_list', properties, flush=True)
                if properties != {'n': 0, 'items': []}:
                    raise ValueError('comparison property list changed')
            header = ReadHeaderGraph(archive.require('Contents/Config-0-ModelHeader'), version)
            config = ReadConfigMut(archive.require('Contents/Config-0'), version, header)
            link = MakeLinkContext(config, manager)
            data = archive.require('Contents/Config-0-ResolvedFeatures')
            print('LINK', link, 'resolved_length', len(data), flush=True)
            modes = ('auto', 'notes-only', 'saved') if group in ('formation', 'checks') else ('auto',)
            for mode in modes:
                events = []
                def context(*args, **kwargs):
                    value = original_context(*args, **kwargs)
                    if mode == 'notes-only':
                        keys = ('moFtrFolder_c', 'moNotesAreaFtrFolder_c')
                        value.LayoutsValue = value.LayoutsValue | {k: KSavedLayouts[k] for k in keys}
                        value.SchemasValue = value.SchemasValue | {k: KSavedAuxTypes[k] for k in keys}
                        value.VirtualValue = value.VirtualValue | {k: v for k, v in KSavedVirtuals.items() if k[0] == 'moNotesAreaFtrFolder_c'}
                    return value
                def body(ctx, reader, node):
                    original_body(ctx, reader, node)
                    if node.ClassValue.NameValue in ('moNotesAreaFtrFolder_c', 'moBaseBody_c'):
                        events.append(('body-end', node.ClassValue.NameValue, node.StartOffset, reader.Cursor.OffsetValue, node.IndexValue))
                def tag(cursor, *args, **kwargs):
                    offset = cursor.OffsetValue
                    value = original_tag(cursor, *args, **kwargs)
                    events.append(('tag', offset, value.KindValue))
                    return value
                resolved.MakeResolvedCtx, resolved.ReadBodyMut, tags.ReadNodeTagMut = context, body, tag
                try:
                    result = resolved.ReadResolvedMut(data, version, config.MapValue, link,
                        ReadSource=(link['cmgr_f658'] == 1 if mode == 'auto' else mode == 'saved'),
                        ObserveBody=lambda reader, node: None)
                    print(mode, 'complete', 'end', len(data), 'map_counter', result.MapValue.CounterValue)
                    if group in ('formation', 'checks') and (mode != 'saved' or result.MapValue.CounterValue != 302):
                        raise ValueError('unexpected folder completion')
                    if group == 'comparison' and result.MapValue.CounterValue != 288:
                        raise ValueError('unexpected comparison map counter')
                    if group == 'imported':
                        raise ValueError('imported body unexpectedly completed')
                except Exception as error:
                    details = TypedStops.traceback_details(error, data)
                    print(mode, 'hold', details['offset'], details['message'])
                    if group in ('formation', 'checks'):
                        expected = (1328, 'unsupported SOLIDWORKS body class moNotesAreaFtrFolder_c schema 1') if mode == 'auto' else (3195, 'unsupported SOLIDWORKS native field path alternate moAtomFeature_c Branch')
                        if mode == 'saved' or (details['offset'], details['message']) != expected:
                            raise ValueError('unexpected folder hold') from error
                        if mode == 'notes-only':
                            print('  fields', details['fields'], 'branches', details['branches'])
                    elif group == 'imported':
                        if (details['offset'], details['message']) != (5104, 'unsupported SOLIDWORKS body class moBaseBody_c schema 1'):
                            raise ValueError('unexpected imported body hold') from error
                    else:
                        raise
                finally:
                    resolved.MakeResolvedCtx, resolved.ReadBodyMut, tags.ReadNodeTagMut = original_context, original_body, original_tag
                ends, following_tags = [], []
                for i, event in enumerate(events):
                    if event[0] == 'body-end':
                        following = next((item for item in events[i + 1:] if item[0] == 'tag'), None)
                        print(' ', event, 'next_tag', following)
                        ends.append(event[2:4]); following_tags.append(following)
                if group in ('formation', 'checks') and mode != 'auto' and (ends != [(1495, 1708), (1300, 1724)] or following_tags != [('tag', 1724, 'ObjectRef')] * 2):
                    raise ValueError('folder intervals or following tag changed')
                if group == 'comparison' and (ends != [(1779, 1992), (1584, 2008)] or following_tags != [('tag', 2008, 'ObjectRef')] * 2):
                    raise ValueError('comparison folder intervals or following tag changed')
                sys.stdout.flush()
    print('\nPASS: disclosed stop observations matched', flush=True)


if __name__ == '__main__':
    main()
