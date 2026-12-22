# SPDX-License-Identifier: MIT
"""List the format conditions that original part files really have, read from their own records."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
KEYS = ('container_version', 'generation', 'native_class', 'schema')
SEEN = {}


def conditions(raw):
    from ClassIdentity import identify_class
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.Adapter import NativePartModel
    archive = SldprtArchive.from_bytes(raw)
    model, records = NativePartModel(archive, None), []
    codes = {op.object_id: op.schema_code for op in model.operations}
    for feature in model.features:
        if feature.native_stream is None or feature.native_offset is None or feature.native_end is None:
            continue
        span = dict(stream=feature.native_stream, offset=feature.native_offset, length=feature.native_end - feature.native_offset)
        typed = identify_class(raw, feature.object_id, span)
        # A rule may name either the typed class schema or the operation schema code; both belong to this record.
        schemas = {typed['schema'], codes.get(feature.object_id)} - {None}
        records.append(dict(object_id=feature.object_id, native_class=typed['native_class'] or feature.class_name, schemas=sorted(schemas)))
    return dict(container_version=archive.format_version, generation=ContainerMo(archive.streams), records=records)


def survey(reader, sources):
    """sources is [[path, sha256]]. A separate process keeps one reader per run."""
    wanted = [s for s in sources if (reader, s[1]) not in SEEN]
    if wanted:
        run = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve())], input=json.dumps(dict(reader=reader, sources=wanted)),
                             capture_output=True, text=True)
        if run.returncode:
            raise ValueError('source conditions unavailable: ' + run.stderr.strip()[-400:])
        SEEN.update({(reader, s[1]): row for s, row in zip(wanted, json.loads(run.stdout), strict=True)})
    return [SEEN[reader, s[1]] for s in sources]


def matches(claimed, actual):
    """A listed condition admits any of its values."""
    return str(actual) in {str(v) for v in (claimed if isinstance(claimed, list) else [claimed])}


def mismatch(rule_conditions, part, object_id=None):
    """Explain why no record of this part, or not the named one, has the claimed conditions."""
    if 'reason' in part:
        return part['reason']
    for key in ('container_version', 'generation'):
        if not matches(rule_conditions[key], part[key]):
            return f'{key} is {part[key]!r}, the rule claims {rule_conditions[key]!r}'
    records = [r for r in part['records'] if object_id is None or r['object_id'] == object_id]
    if not any(matches(rule_conditions['native_class'], r['native_class']) and any(matches(rule_conditions['schema'], s) for s in r['schemas']) for r in records):
        return f"no record has class {rule_conditions['native_class']!r} with schema {rule_conditions['schema']!r}"
    return None


def main():
    request = json.load(sys.stdin)
    reader = Path(request['reader']).resolve() / 'src'
    sys.path[:0] = [str(reader), str(HERE)]
    from RuleContract import pinned_bytes
    import convert
    if not Path(convert.__file__).resolve().is_relative_to(reader):
        raise ValueError('another reader was imported')
    result = []
    for path, pin in request['sources']:
        try:
            result.append(conditions(pinned_bytes(path, pin, ROOT)))
        except Exception as error:
            result.append(dict(reason='unreadable: ' + type(error).__name__ + ': ' + str(error)[:300]))
    json.dump(result, sys.stdout)


if __name__ == '__main__':
    main()
