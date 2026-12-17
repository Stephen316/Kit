# SPDX-License-Identifier: MIT
"""Apply a qualified extrusion model provisionally to a pinned unseen source."""
import json
from hashlib import sha256
from pathlib import Path

from ExtrusionDimensions import Dimensions, Shape
from PublishExtrusion import Revalidate
from Records import digest


def Inspect(raw, owner_id):
    from convert import open_document
    doc = open_document(raw, source_format='solidworks.sldprt', strict=True,
                        include_brep=False, include_tessellation=False)
    owners = [f for f in doc.feature_timeline if f.id == owner_id
              and f.attributes.get('native_type') == 'Extrusion']
    if len(owners) != 1:
        raise ValueError('unknown or ambiguous extrusion owner')
    owner, = owners
    dims = Dimensions(raw, owner)
    schema = owner.attributes.get('schema_code')
    if schema is None:
        raise ValueError('extrusion schema missing')
    return dict(shape=Shape(owner.attributes, dims), schema=schema, dimensions=dims)


def Project(publication_path, publication_sha256, intent_path, intent_sha256, reservations,
            working_reader, config_path, config_sha256, source_path, source_sha256, owner_id, build=None):
    raw_publication = Path(publication_path).read_bytes()
    if sha256(raw_publication).hexdigest() != publication_sha256:
        raise ValueError('publication changed')
    publication = json.loads(raw_publication)
    if (publication['schema'] != 1 or publication['intent_sha256'] != intent_sha256
            or publication['reader_digest'] != digest(working_reader)
            or publication['reader_revision'] != working_reader['revision']
            or publication['config_sha256'] != config_sha256):
        raise ValueError('publication scope differs')
    if build is not None and build != publication['build']:
        raise ValueError('source build is outside qualified evidence')
    source = Path(source_path).read_bytes()
    if sha256(source).hexdigest() != source_sha256:
        raise ValueError('working source changed')
    if source_sha256 in publication['measured_sources']:
        raise ValueError('source is not unseen')
    intent, cases = Revalidate(intent_path, intent_sha256, publication['qualification'], reservations,
                               working_reader, config_path, config_sha256)
    if publication['model_sha256'] != digest(intent['model']) or publication['build'] != intent['pins']['build']:
        raise ValueError('publication model or build changed')
    schemas = set()
    from convert import open_document
    for case in cases:
        for sample in case['samples']:
            if sample['build'] != publication['build']:
                raise ValueError('different native build')
            doc = open_document(sample['raw'], source_format='solidworks.sldprt', strict=True,
                                include_brep=False, include_tessellation=False)
            owners = [f for f in doc.feature_timeline if f.name == 'RecipeFeature'
                      and f.attributes.get('native_type') == 'Extrusion']
            if len(owners) != 1 or owners[0].attributes.get('schema_code') is None:
                raise ValueError('independent evidence lacks unique schema owner')
            schemas.add(owners[0].attributes['schema_code'])
    observed = Inspect(source, owner_id)
    if observed['shape'] != intent['model']['shape'] or observed['schema'] not in schemas:
        raise ValueError('source extrusion signature is outside independent evidence')
    fields = {field:observed['dimensions'][name] for field,name in intent['model']['fields'].items()}
    if Path(source_path).read_bytes() != source or Path(publication_path).read_bytes() != raw_publication:
        raise ValueError('projection inputs changed')
    for case in cases:
        reservations.check_owner(intent_sha256, set(case['tokens']))
    return dict(status='provisional', source=source_sha256, owner=owner_id, fields=fields,
                build=build, build_status='unknown' if build is None else 'matches_independent_evidence',
                intent_sha256=intent_sha256, native_acceptance='not_established')
