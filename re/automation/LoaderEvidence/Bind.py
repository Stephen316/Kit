import argparse
import json
import re
import secrets
from pathlib import Path

from Identity import digest_file, digest_tree, local_path


def main():
    parser = argparse.ArgumentParser(description='Operator-only local loader binding; never expose this command to a model')
    for name in ('target', 'target-sha256', 'target-version', 'node', 'rea', 'ghidra', 'java', 'store'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+', args.target_version):
        raise ValueError('target_version_invalid')
    store = local_path(args.store, directory=True)
    config_path = store / 'Binding.json'
    key_path = store / 'Receipt.key'
    if config_path.exists() or key_path.exists():
        raise ValueError('binding_already_exists')
    target = local_path(args.target)
    if digest_file(target) != args.target_sha256.lower():
        raise ValueError('operator_target_digest_mismatch')
    node = local_path(args.node)
    config = {'schema': 1, 'target': str(target), 'target_sha256': digest_file(target),
              'target_version': args.target_version, 'node': str(node), 'node_sha256': digest_file(node),
              'store': str(store)}
    for name in ('rea', 'ghidra', 'java'):
        root = local_path(getattr(args, name), directory=True)
        if name == 'rea' and root.parent.name != 'node_modules':
            raise ValueError('rea_requires_node_modules_parent')
        config[name] = str(root)
        config[name + '_sha256'] = digest_tree(root)
    config['dependencies_sha256'] = digest_tree(Path(config['rea']).parent)
    package = json.loads((Path(config['rea']) / 'package.json').read_text(encoding='utf-8'))
    if package.get('name') != 'rea-agents' or package.get('version') != '6.7.0':
        raise ValueError('rea_version_refused')
    properties = (Path(config['ghidra']) / 'Ghidra/application.properties').read_text(encoding='utf-8')
    if 'application.version=12.1.2\n' not in properties:
        raise ValueError('ghidra_version_refused')
    if not (Path(config['java']) / 'bin/java.exe').is_file():
        raise ValueError('windows_java_required')
    with key_path.open('xb') as stream:
        stream.write(secrets.token_bytes(32))
    with config_path.open('x', encoding='utf-8') as stream:
        json.dump(config, stream, indent=2)
    print(json.dumps({'binding_sha256': digest_file(config_path), 'status': 'bound'}))


if __name__ == '__main__':
    main()
