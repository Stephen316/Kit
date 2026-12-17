# SPDX-License-Identifier: MIT
"""Attach a pinned source-only assembly audit to a working-file receipt."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile


def Annotate(entry, folder, reader):
    if Path(entry['source']).suffix.casefold() != '.sldasm':
        return
    try:
        folder = Path(folder)
        target = folder / 'document.json'
        if entry.get('strict') is not True or entry.get('revision') != reader['revision']:
            raise ValueError('strict working reader receipt required')
        proc = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).resolve())],
                              input=json.dumps([entry, str(target), reader]).encode(),
                              capture_output=True, timeout=180)
        if proc.returncode:
            raise ValueError(proc.stderr.decode(errors='replace')[-350:])
        result = json.loads(proc.stdout)
        if not result['comparison']['all_match']:
            raise ValueError('serialized occurrence transforms differ from saved source')
        artifact = folder / 'AssemblyPlacement.json'
        with tempfile.NamedTemporaryFile(dir=folder, prefix='.assembly-placement-', delete=False) as temp:
            temporary = Path(temp.name)
            temp.write(proc.stdout)
        try:
            temporary.replace(artifact)
        finally:
            temporary.unlink(missing_ok=True)
        audit = result['audit']
        entities = [e for mate in audit['mates'] for e in mate['entities']]
        entry['assembly_placement'] = dict(status='source_consistent', artifact=artifact.name,
            sha256=sha256(proc.stdout).hexdigest(), occurrences=len(audit['occurrences']),
            mates=len(audit['mates']), entities=len(entities),
            entities_with_selectors=sum(bool(e['persistent_references']) for e in entities),
            topology='unresolved', native_acceptance='not_established')
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        entry['assembly_placement'] = dict(status='held', reason=str(exc)[-350:],
                                           topology='unresolved', native_acceptance='not_established')


def _run(entry, document_path, reader):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here / 'Independent'), str(here), str(here.parents[1])]
    from AssemblyPlacementAudit import Inspect, CompareDocument
    document = Path(document_path).read_bytes()
    if sha256(document).hexdigest() != entry['document']:
        raise ValueError('working document pin changed')
    parsed = json.loads(document)
    if (entry.get('strict') is not True or entry.get('revision') != reader['revision']
            or parsed['source']['sha256'] != entry['sha256']
            or parsed['source']['path'] != entry['source']
            or parsed['source']['format_id'] != 'solidworks.sldasm'):
        raise ValueError('working receipt and document binding changed')
    audit = Inspect(entry['source'], entry['sha256'], reader)
    comparison = CompareDocument(audit, document_path, entry['document'])
    return dict(audit=audit, comparison=comparison)


if __name__ == '__main__':
    print(json.dumps(_run(*json.load(sys.stdin)), allow_nan=False, ensure_ascii=True))
