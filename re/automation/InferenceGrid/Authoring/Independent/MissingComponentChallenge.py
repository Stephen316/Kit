# SPDX-License-Identifier: MIT
"""Run an offline missing-versus-present working assembly component challenge."""
import json
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory

from ProgressCapture import Worktree

ROOT = Path(__file__).resolve().parents[5]


def Challenge(assembly_path, assembly_sha256, candidates, reader, control_revision):
    assembly = Path(assembly_path).resolve(strict=True)
    raw = assembly.read_bytes()
    if assembly.suffix.lower() != '.sldasm' or sha256(raw).hexdigest() != assembly_sha256:
        raise ValueError('assembly source changed')
    sdk = Path(reader['root']).resolve(strict=True)
    Worktree(ROOT,control_revision)
    Worktree(sdk,reader['revision'])
    if sha256((sdk/'re/automation/Corpus.json').read_bytes()).hexdigest() != reader['manifest_sha256']:
        raise ValueError('reader manifest changed')
    sources = []
    seen = {assembly.name.casefold()}
    for item in candidates:
        path = Path(item['path']).resolve(strict=True)
        content = path.read_bytes()
        if (path.suffix.lower() not in ('.sldprt','.sldasm') or path.name.casefold() in seen
                or sha256(content).hexdigest()!=item['sha256']):
            raise ValueError('candidate source changed or has ambiguous name')
        seen.add(path.name.casefold())
        sources.append((path,content,item['sha256']))
    if not sources:
        raise ValueError('explicit pinned component candidates required')
    runner = '''import json,sys
from pathlib import Path
sys.path[:0]=[sys.argv[1],sys.argv[2]]
from InferenceGrid.Authoring.WorkingFiles import Run
request=json.load(sys.stdin)
Run([request["source"]],Path(request["output"]),request["reader"])
'''
    with TemporaryDirectory() as work:
        work = Path(work).resolve()
        documents = []
        for variant in ('missing','present'):
            folder = work/variant
            folder.mkdir()
            source = folder/assembly.name
            source.write_bytes(raw)
            if variant=='present':
                for path,content,_ in sources:
                    (folder/path.name).write_bytes(content)
            output = folder/'result'
            output.mkdir()
            proc = subprocess.run([sys.executable,'-I','-B','-c',runner,str(ROOT/'re/automation'),
                str(ROOT/'re/automation/InferenceGrid/Authoring')],cwd=ROOT,
                input=json.dumps(dict(source=str(source),output=str(output),reader=reader)).encode(),
                capture_output=True,timeout=600)
            if proc.returncode:
                raise ValueError('offline assembly challenge refused: '+proc.stderr.decode(errors='replace')[-500:])
            index = json.loads((output/'Output/Documents.json').read_bytes())
            row = index['documents'].get(str(source))
            if not row or not row['strict'] or row['sha256'] != assembly_sha256:
                raise ValueError('strict assembly receipt missing')
            document_raw = (output/'Output'/row['directory']/'document.json').read_bytes()
            if sha256(document_raw).hexdigest()!=row['document']:
                raise ValueError('assembly document changed')
            document = json.loads(document_raw)
            definitions = {d['id']:d for d in document['assembly']['definitions']['$tuple']}
            documents.append((row,definitions))
        before,after = documents[0][1],documents[1][1]
        if before.keys()!=after.keys():
            raise ValueError('assembly definition roster changed')
        comparisons = []
        for path,content,pin in sources:
            ids = [key for key,d in before.items() if PureWindowsPath(d['source_path']).name.casefold()==path.name.casefold()]
            if not ids:
                raise ValueError('candidate name is not an assembly reference')
            for key in ids:
                prior,current=before[key],after[key]
                if (prior['source_sha256'] or prior['document_id'] or current['source_sha256'] != pin
                        or not current['document_id'] or prior['configuration_name'] != current['configuration_name']
                        or prior['source_path'] != current['attributes'].get('native_source_path',current['source_path'])):
                    raise ValueError('missing-present component transition did not match')
                edge, = [e for e in documents[1][0]['components'] if e['definition']==key]
                if edge['sha256'] != pin or edge['status'] not in ('linked','linked_with_holds'):
                    raise ValueError('candidate child did not complete recursive intake')
                comparisons.append(dict(definition=key,native_reference=prior['source_path'],
                    configuration=prior['configuration_name'],candidate_sha256=pin,
                    missing_document_id=prior['document_id'],present_document_id=current['document_id'],
                    child_status=edge['status']))
    if (assembly.read_bytes()!=raw or any(path.read_bytes()!=content for path,content,_ in sources)):
        raise ValueError('challenge source changed during replay')
    Worktree(ROOT,control_revision)
    Worktree(sdk,reader['revision'])
    return dict(status='offline_resolution_observed',assembly_sha256=assembly_sha256,
                control_revision=control_revision,reader_revision=reader['revision'],comparisons=comparisons,
                candidate_identity='not_established',qualification='not_established',
                native_acceptance='not_established')
