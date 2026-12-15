import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description='Operator-only private owner-trace project copy and source binding')
    parser.add_argument('--operator', required=True, type=Path)
    parser.add_argument('--operator-sha256', required=True)
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--project-sha256', required=True)
    parser.add_argument('--project-name', required=True)
    parser.add_argument('--store', required=True, type=Path)
    args = parser.parse_args()
    try:
        if digest(args.operator) != args.operator_sha256 or not re.fullmatch('[A-Za-z][A-Za-z0-9]{1,63}', args.project_name):
            raise ValueError('operator_refused')
        operator = json.loads(args.operator.read_bytes())
        model = operator['model']
        if model['revision'] != '445c6db570163d7211cd3ececd5dbc35f7c5063c':
            raise ValueError('source_revision_refused')
        source = Path(model['root']) / 're/automation/LoaderEvidence/Identity.py'
        expected = subprocess.check_output(['git', '-c', 'safe.directory=' + model['root'], '-C', model['root'],
                                            'show', model['revision'] + ':re/automation/LoaderEvidence/Identity.py'],
                                           stderr=subprocess.DEVNULL)
        if source.read_bytes().replace(b'\r\n', b'\n') != expected:
            raise ValueError('source_pin_refused')
        spec = importlib.util.spec_from_file_location('PinnedLoaderIdentity', source)
        identity = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(identity)
        binding = identity.local_path(model['binding'])
        if digest(binding) != model['binding_sha256']:
            raise ValueError('binding_refused')
        config = json.loads(binding.read_bytes())
        identity.verify_identity(config)
        if config['target_sha256'] != '2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99':
            raise ValueError('target_scope_refused')
        project = identity.local_path(str(args.project), directory=True)
        if identity.digest_tree(project) != args.project_sha256:
            raise ValueError('project_pin_refused')
        identity.local_path(str(args.store.parent), directory=True)
        if args.store.exists() or not args.store.is_absolute() or '..' in args.store.parts:
            raise ValueError('fresh_store_required')
        args.store.mkdir()
        copied = args.store / 'Project'
        shutil.copytree(project, copied)
        if identity.digest_tree(project) != args.project_sha256 or identity.digest_tree(copied) != args.project_sha256:
            raise ValueError('project_copy_changed')
        if not (copied / (args.project_name + '.gpr')).is_file():
            raise ValueError('project_name_mismatch')
        identity.verify_identity(config)
        (args.store / 'Receipt.key').write_bytes(os.urandom(32))
        sources = {str(Path(__file__).with_name(name).resolve()): digest(Path(__file__).with_name(name))
                   for name in ('Host.py', 'Pe.py', 'Process.py', 'Validate.py', 'OwnerTrace.java')}
        output = dict(schema=1, binding=str(binding), binding_sha256=model['binding_sha256'], identity=str(source),
                      identity_sha256=digest(source), store=str(args.store), project=str(copied),
                      project_name=args.project_name, project_sha256=args.project_sha256, sources=sources)
        path = args.store / 'Config.local.json'
        with path.open('x', encoding='utf-8') as stream:
            json.dump(output, stream, indent=2)
        print(json.dumps(dict(status='private_copy_verified', config_sha256=digest(path), project_sha256=args.project_sha256)))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print(json.dumps(dict(status='refused', reason='operator_binding_or_copy_check_failed')))
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
