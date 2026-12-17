# SPDX-License-Identifier: MIT
"""Publish and consume only freshly revalidated measured extrusion fields."""
import json
import os
import sys
from hashlib import sha256
from pathlib import Path

from ExtrusionReservations import ExtrusionReservations
from IngestExtrusion import Ingest
from ProgressCapture import Worktree
from QualifyExtrusion import QualifyCases
from Records import digest


def Revalidate(intent_path, intent_sha256, qualification, reservations, working_reader,
               config_path, config_sha256):
    if not isinstance(reservations, ExtrusionReservations):
        raise ValueError('live reservation ledger required')
    intent_raw = Path(intent_path).read_bytes()
    if sha256(intent_raw).hexdigest() != intent_sha256:
        raise ValueError('frozen intent changed')
    intent = json.loads(intent_raw)
    if intent['source_pins'].get('reader_revision') != digest(working_reader):
        raise ValueError('reader was not frozen with the model')
    reader = Path(working_reader['root']).resolve(strict=True)
    reader_revision = working_reader['revision']
    Worktree(reader, reader_revision)
    manifest = reader/'re/automation/Corpus.json'
    if sha256(manifest.read_bytes()).hexdigest() != working_reader['manifest_sha256']:
        raise ValueError('reader manifest changed')
    src = reader/'src'
    sys.path.insert(0, str(src))
    import convert
    if not Path(convert.__file__).resolve(strict=True).is_relative_to(src):
        raise ValueError('loaded reader differs from frozen reader')
    replay=qualification.get("plan_replay")
    cases = Ingest(intent_path, intent_sha256, config_path, config_sha256,
                   replay=replay,check_owner=reservations.check_owner)
    actual = QualifyCases(intent_path, intent_sha256, cases, reservations.check_owner)
    if replay:
        actual["plan_replay"]=replay
    if actual != qualification or actual['status'] != 'qualified_field':
        raise ValueError('qualification does not match live independent evidence')
    Worktree(reader, reader_revision)
    if Path(intent_path).read_bytes() != intent_raw:
        raise ValueError('frozen intent changed during validation')
    return intent, cases


def Publish(intent_path, intent_sha256, qualification, reservations, working_reader,
            config_path, config_sha256, destination):
    intent, cases = Revalidate(intent_path, intent_sha256, qualification, reservations, working_reader,
                               config_path, config_sha256)
    records = {}
    for case in cases:
        for sample in case['samples']:
            source = sample['source']
            if source in records:
                raise ValueError('duplicate measured source')
            native, = [f for f in sample['native']['feature_tree'] if f['name'] == 'RecipeFeature']
            records[source] = dict(build=sample['build'], checkpoint=sample['checkpoint'],
                                   fields={key:native['operation'][key] for key in intent['model']['fields']})
    publication = dict(schema=1, intent_sha256=intent_sha256, model_sha256=digest(intent['model']),
                       reader_revision=working_reader['revision'], reader_digest=digest(working_reader), build=intent['pins']['build'],
                       config_sha256=config_sha256, qualification=qualification,
                       measured_sources=records, native_acceptance='not_established')
    path = Path(destination).absolute()
    if path.parent.resolve(strict=True) != path.parent or path.is_symlink():
        raise ValueError('publication destination redirected')
    raw = (json.dumps(publication, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    if path.exists():
        if not path.is_file() or path.read_bytes()!=raw:
            raise ValueError("conflicting extrusion publication")
        return dict(path=str(path),sha256=sha256(raw).hexdigest(),status="revalidated_measured_fields")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return dict(path=str(path), sha256=sha256(raw).hexdigest(), status='published_measured_fields')


def Consume(publication_path, publication_sha256, intent_path, intent_sha256, reservations,
            working_reader, config_path, config_sha256, source_path, build):
    publication_raw = Path(publication_path).read_bytes()
    if sha256(publication_raw).hexdigest() != publication_sha256:
        raise ValueError('publication changed')
    publication = json.loads(publication_raw)
    if (publication['schema'] != 1 or publication['intent_sha256'] != intent_sha256
            or publication['reader_revision'] != working_reader['revision'] or publication['reader_digest'] != digest(working_reader) or publication['build'] != build
            or publication['config_sha256'] != config_sha256):
        raise ValueError('publication scope differs')
    raw = Path(source_path).read_bytes()
    source = sha256(raw).hexdigest()
    if source not in publication['measured_sources']:
        raise ValueError('source has no independent native measurement')
    intent, cases = Revalidate(intent_path, intent_sha256, publication['qualification'], reservations,
                               working_reader, config_path, config_sha256)
    if publication['model_sha256'] != digest(intent['model']):
        raise ValueError('published model changed')
    samples = [s for c in cases for s in c['samples'] if s['source'] == source and s['raw'] == raw]
    if len(samples) != 1 or samples[0]['build'] != build:
        raise ValueError('measured source no longer matches evidence')
    sample, = samples
    feature, = [f for f in sample['native']['feature_tree'] if f['name'] == 'RecipeFeature']
    expected = dict(build=sample['build'], checkpoint=sample['checkpoint'],
                    fields={key:feature['operation'][key] for key in intent['model']['fields']})
    if publication['measured_sources'][source] != expected or Path(publication_path).read_bytes() != publication_raw:
        raise ValueError('publication no longer matches measured evidence')
    return dict(source=source, build=build, fields=expected['fields'],
                intent_sha256=intent_sha256, native_acceptance='not_established')
