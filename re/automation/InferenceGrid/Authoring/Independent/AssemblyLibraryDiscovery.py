# SPDX-License-Identifier: MIT
"""Discover pinned assembly dependencies under explicit native-to-local roots."""
import json
from hashlib import sha256
from pathlib import Path, PureWindowsPath


def _pinned(path, pin):
    path = Path(path).absolute()
    if path.is_symlink() or path.resolve(strict=True) != path:
        raise ValueError('redirected evidence path')
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError('evidence digest changed')
    return path, raw


def _parts(value, *, absolute):
    path = PureWindowsPath(value)
    if path.is_absolute() != absolute or not path.parts or '..' in path.parts:
        raise ValueError('invalid native or relative component path')
    if not absolute and (path.drive or path.root):
        raise ValueError('component path must be relative')
    return tuple(part.casefold() for part in path.parts)


def Discover(receipt_path, receipt_sha256, document_path, document_sha256, libraries,
             reader, control_revision, *, challenge=False, isolate=False):
    receipt_path, receipt_raw = _pinned(receipt_path,receipt_sha256)
    document_path, document_raw = _pinned(document_path,document_sha256)
    receipt, document = json.loads(receipt_raw),json.loads(document_raw)
    from ProgressCapture import Worktree
    reader_root = Path(reader['root']).resolve(strict=True)
    Worktree(reader_root,reader['revision'])
    if sha256((reader_root/'re/automation/Corpus.json').read_bytes()).hexdigest() != reader['manifest_sha256']:
        raise ValueError('reader manifest changed')
    if (receipt.get('strict') is not True or receipt.get('document') != document_sha256
            or receipt.get('revision') != reader['revision']
            or document['source']['sha256'] != receipt['sha256']
            or document['source']['path'] != receipt['source']
            or document['source']['format_id'] != 'solidworks.sldasm'):
        raise ValueError('assembly receipt or reader binding changed')
    source, source_raw = _pinned(receipt['source'],receipt['sha256'])
    mappings = []
    for library in libraries:
        prefix = _parts(library['native_root'],absolute=True)
        root = Path(library['local_root']).absolute()
        if root.is_symlink() or root.resolve(strict=True) != root or not root.is_dir():
            raise ValueError('library root redirected or unavailable')
        files = {}
        for name,pin in library['files'].items():
            parts = _parts(name,absolute=False)
            if parts in files or not isinstance(pin,str) or len(pin)!=64 or set(pin)-set('0123456789abcdef'):
                raise ValueError('ambiguous relative path or invalid file pin')
            files[parts] = pin
        mappings.append((prefix,root,files))
    if not mappings:
        raise ValueError('explicit library roots required')
    definitions = document['assembly']['definitions']['$tuple']
    seen, results, challenge_candidates = set(), [], {}
    for definition in definitions:
        identity = definition['id']
        if identity in seen:
            raise ValueError('duplicate assembly definition')
        seen.add(identity)
        if identity == document['assembly']['root_definition_id']:
            continue
        if definition.get('document_id') or definition.get('source_sha256'):
            continue
        item = dict(definition=identity,native_reference=definition["source_path"],configuration=definition['configuration_name'],
                    status='held',reason='no explicit pinned relative-path mapping')
        try:
            native = definition['source_path']
            native_parts = _parts(native,absolute=True)
            options = []
            for prefix,root,files in mappings:
                if native_parts[:len(prefix)] != prefix or len(native_parts)<=len(prefix):
                    continue
                relative = native_parts[len(prefix):]
                if relative in files:
                    options.append((root,relative,files[relative]))
            if len(options)>1:
                raise ValueError('conflicting explicit library mappings')
            if not options:
                results.append(item)
                continue
            root,relative,pin = options[0]
            native_components = PureWindowsPath(native).parts[-len(relative):]
            path = root
            for component in native_components:
                path = path/component
                if path.is_symlink() or getattr(path,'is_junction',lambda:False)():
                    raise ValueError('component path contains a redirect')
            if not path.exists():
                item['reason'] = 'explicitly pinned component file is absent'
                results.append(item)
                continue
            if path.resolve(strict=True) != path or not path.is_relative_to(root) or not path.is_file():
                raise ValueError('component escaped or redirected from library root')
            if sha256(path.read_bytes()).hexdigest()!=pin:
                raise ValueError('pinned component file changed')
            expected = {'part':'.sldprt','assembly':'.sldasm'}.get(definition['kind']['value'])
            if expected is None or path.suffix.casefold()!=expected:
                raise ValueError('component file type differs from definition')
            item.update(status='candidate',reason='explicit path and file pin matched; native identity unverified',
                        path=str(path),sha256=pin)
            key = str(path)
            if key in challenge_candidates and challenge_candidates[key] != pin:
                raise ValueError('conflicting candidate pins')
            challenge_candidates[key] = pin
        except (ValueError,OSError,RuntimeError) as exc:
            if not isolate or challenge:
                raise
            item.update(status="held",reason=str(exc)[:240])
        results.append(item)
    experiment = None
    if challenge and challenge_candidates:
        from MissingComponentChallenge import Challenge
        experiment = Challenge(source,receipt['sha256'],
                               [dict(path=p,sha256=pin) for p,pin in sorted(challenge_candidates.items())],
                               reader,control_revision)
    if (receipt_path.read_bytes()!=receipt_raw or document_path.read_bytes()!=document_raw
            or source.read_bytes()!=source_raw
            or any(sha256(Path(p).read_bytes()).hexdigest()!=pin for p,pin in challenge_candidates.items())):
        raise ValueError('assembly dependency evidence changed during discovery')
    Worktree(reader_root,reader['revision'])
    return dict(status='candidates' if challenge_candidates else 'held',source_sha256=receipt['sha256'],
                document_sha256=document_sha256,reader_revision=reader['revision'],components=results,
                challenge=experiment,linkage='not_established',capture_authorized=False,
                native_acceptance='not_established')
