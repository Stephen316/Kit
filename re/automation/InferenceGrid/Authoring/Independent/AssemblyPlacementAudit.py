# SPDX-License-Identifier: MIT
"""Inspect source-owned assembly placement and mate references without solving mates."""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path

from ProgressCapture import Worktree


def Inspect(source_path, source_sha256, reader):
    source = Path(source_path).resolve(strict=True)
    raw = source.read_bytes()
    if source.suffix.casefold() != '.sldasm' or sha256(raw).hexdigest() != source_sha256:
        raise ValueError('assembly source pin mismatch')
    root = Path(reader['root']).resolve(strict=True)
    Worktree(root, reader['revision'])
    if sha256((root / 're/automation/Corpus.json').read_bytes()).hexdigest() != reader['manifest_sha256']:
        raise ValueError('reader manifest changed')
    sys.path.insert(0, str(root / 'src'))
    import convert
    if not Path(convert.__file__).resolve(strict=True).is_relative_to(root / 'src'):
        raise ValueError('wrong reader already loaded')
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Assembly.Assembly import DecodeNativeAsm
    from convert.adapters.solidworks.Core.Adapter import MateInstance, SldprtFormatError

    native = DecodeNativeAsm(SldprtArchive.from_bytes(raw), IncludeTessellation=False)
    items = {x.object_id: x for x in native.occurrences}
    if len(items) != len(native.occurrences):
        raise ValueError('duplicate occurrence ids')
    occurrences = []
    for item in native.occurrences:
        v = item.transform
        if len(v) != 16 or not all(math.isfinite(x) for x in v):
            raise ValueError('invalid native transform')
        # swTransform's adapter convention changes translation from metres to millimetres.
        matrix = [[v[0], v[4], v[8], v[12] * 1000],
                  [v[1], v[5], v[9], v[13] * 1000],
                  [v[2], v[6], v[10], v[14] * 1000],
                  [v[3], v[7], v[11], v[15]]]
        occurrences.append(dict(id=item.object_id, owner_definition_id=item.owner_definition_id,
                                definition_id=item.definition_id, name=item.name,
                                native_transform=list(v), matrix_mm=matrix))
    mates = []
    for group in native.mate_lists:
        for mate in group.mates:
            entities = []
            for entity in mate.entities:
                try:
                    path = MateInstance(native, {k: k for k in items}, entity.component_path)
                    resolution = 'unique_name_path' if path else 'unresolved'
                except (ValueError, SldprtFormatError):
                    path, resolution = (), 'ambiguous'
                entities.append(dict(component_path=entity.component_path,
                                     occurrence_ids=list(path), path_resolution=resolution,
                                     persistent_references=list(entity.persistent_references),
                                     topology='unresolved', frame='unresolved'))
            mates.append(dict(name=mate.name, kind=mate.kind, owner_definition_id=mate.owner_definition_id,
                              stream=group.stream, record_offset=mate.record_offset,
                              record_length=mate.record_length, alignment_code=mate.alignment_code,
                              dimensions=[dict(name=d.name, value=d.value, value_offset=d.value_offset)
                                          for d in mate.dimensions], entities=entities))
    paths = [dict(occurrence_id=p.occurrence_id, definition_id=p.definition_id,
                  path=p.path, depth=p.depth) for p in native.occurrence_paths]
    if source.read_bytes() != raw:
        raise ValueError('assembly changed during inspection')
    Worktree(root, reader['revision'])
    return dict(source_sha256=source_sha256, reader=reader, occurrences=occurrences,
                occurrence_paths=paths, mates=mates,
                placement_authority='xml_semantic_mirror_only',
                nested_composition='unverified', native_acceptance='not_established')


def CompareDocument(audit, document_path, document_sha256):
    """Compare source placement values to a pinned serialized neutral document."""
    path = Path(document_path).resolve(strict=True)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != document_sha256:
        raise ValueError('document pin mismatch')
    doc = json.loads(raw)
    instance_values = doc['assembly']['instances']['$tuple']
    instances = {v['id']: v for v in instance_values}
    if len(instances) != len(instance_values):
        raise ValueError('duplicate document occurrence ids')
    expected_ids = {f"sldasm:instance:{x['id']}" for x in audit['occurrences']}
    if set(instances) != expected_ids:
        raise ValueError('document occurrence roster differs')
    results = []
    for occurrence in audit['occurrences']:
        instance = instances[f"sldasm:instance:{occurrence['id']}"]
        actual = instance['transform']['values']['$tuple']
        expected = [v for row in occurrence['matrix_mm'] for v in row]
        results.append(dict(id=occurrence['id'], matrix_match=actual == expected,
                            native_values_match=instance['attributes']['native_transform']['$tuple'] == occurrence['native_transform']))
    if path.read_bytes() != raw:
        raise ValueError('document changed during comparison')
    return dict(document_sha256=document_sha256, source_sha256=audit['source_sha256'],
                matches=results, all_match=all(x['matrix_match'] and x['native_values_match'] for x in results),
                comparison='serialized_reader_consistency_only', native_acceptance='not_established')
