import hashlib
import json
from pathlib import Path


def digest_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def local_path(value, directory=False):
    path = Path(value)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('absolute_local_path_required')
    for parent in (path, *path.parents):
        if parent.is_symlink() or getattr(parent, 'is_junction', lambda: False)():
            raise ValueError('linked_path_refused')
        if (parent / '.git').exists():
            raise ValueError('repository_path_refused')
    path = path.resolve(strict=True)
    if path.is_dir() != directory:
        raise ValueError('path_kind_mismatch')
    if str(path).startswith(('\\\\', '//')):
        raise ValueError('network_path_refused')
    return path


def digest_tree(path):
    digest = hashlib.sha256()
    for member in sorted(path.rglob('*')):
        if member.is_symlink() or getattr(member, 'is_junction', lambda: False)():
            raise ValueError('linked_tool_tree_refused')
        if member.is_file():
            digest.update(member.relative_to(path).as_posix().encode())
            digest.update(b'\0')
            digest.update(bytes.fromhex(digest_file(member)))
    return digest.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def verify_identity(config):
    target = local_path(config['target'])
    if digest_file(target) != config['target_sha256']:
        raise ValueError('stale_target')
    node = local_path(config['node'])
    if digest_file(node) != config['node_sha256']:
        raise ValueError('stale_node')
    for name in ('rea', 'ghidra', 'java'):
        root = local_path(config[name], directory=True)
        if digest_tree(root) != config[name + '_sha256']:
            raise ValueError('stale_tool_tree')
    if digest_tree(Path(config['rea']).parent) != config['dependencies_sha256']:
        raise ValueError('stale_dependency_tree')
    return target, node
