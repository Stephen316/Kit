# SPDX-License-Identifier: MIT
"""Drive DirectionCaptureRequests as separate processes: determinism, every refusal and one binding of synthetic captures."""
from hashlib import sha256
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
COMMAND = HERE / 'DirectionCaptureRequests.py'
FROZEN = 're/automation/Acceptance/PrincipalBossDirectionCapture'
SEED = 'pbd4-capture-1'
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE.parents[2])]

from DirectionCaptureRequests import PLANES, author_request, planning

# Sketch axes of each principal plane in world coordinates; only these synthetic records use them.
AXES = {'Front Plane': ((1, 0, 0), (0, 1, 0)), 'Top Plane': ((1, 0, 0), (0, 0, -1)), 'Right Plane': ((0, 0, -1), (0, 1, 0))}
passed = []


def run(*args):
    result = subprocess.run([sys.executable, '-B', str(COMMAND), *map(str, args)], capture_output=True, text=True, encoding='utf-8', timeout=300)
    return result.returncode, result.stdout, result.stderr


def ok(name, *args):
    code, out, err = run(*args)
    if code != 0:
        raise SystemExit(f'FAIL {name}: exit {code}: {err.strip()}')
    passed.append(name)
    return json.loads(out)


def refused(name, expected, *args):
    code, out, err = run(*args)
    if code != 2 or not err.startswith('refused: ') or expected not in err:
        raise SystemExit(f'FAIL {name}: exit {code}, wanted refusal containing {expected!r}, got {err.strip() or out.strip()!r}')
    passed.append(name + ' -> ' + err.strip().removeprefix('refused: '))


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def tree(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob('*')) if p.is_file()}


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8', newline='\n')


def requests(split):
    return [json.loads((split.parent / e['request']).read_bytes()) for c in json.loads(split.read_bytes())['cases'] for e in c['saves']]


def synthetic(split, folder):
    """Records a perfect capture would give, labelled synthetic; the part files are placeholders, not SOLIDWORKS parts."""
    folder.mkdir()
    for request in requests(split):
        part = request['part']
        u, v = AXES[part['sketch_plane']]
        normal = [(-1 if part['reverse_direction'] else 1) * n for n in PLANES[part['sketch_plane']]]
        cu, cv = request['planning']['profile_centroid_mm']
        centre = [cu * a + cv * b + part['depth_mm'] / 2 * n + 0.0 for a, b, n in zip(u, v, normal)]
        raw = ('SYNTHETIC PLACEHOLDER, NOT A SOLIDWORKS PART: ' + request['save'] + '\n').encode()
        (folder / request['file']).write_bytes(raw)
        record = dict(request['record']['template'], synthetic=True, source_sha256=sha256(raw).hexdigest(), solidworks_revision='synthetic',
                      save_status=dict(saved=True, errors=0, warnings=0), open_status=dict(errors=0, warnings=0),
                      native_body_count=1, surface_body_count=0, volume_mm3=request['planning']['expected_volume_mm3'], centre_of_mass_mm=centre,
                      parameters={k: part[k] for k in ('sketch_plane', 'reverse_direction', 'depth_mm', 'profile_mm')})
        save_json(folder / request['record']['file'], record)
    return folder


def edit(folder, save, change):
    path = folder / (save + '.json')
    record = json.loads(path.read_bytes())
    change(record)
    save_json(path, record)


def main():
    with tempfile.TemporaryDirectory(prefix='dcr') as scratch:
        scratch = Path(scratch).resolve()
        first, again, other = scratch / 'First', scratch / 'Again', scratch / 'Other'
        revision = git('log', '-1', '--format=%H', 'HEAD', '--', FROZEN + '/Split.json').decode().strip()
        frozen = ok('freeze', 'freeze', '--seed', SEED, '--output', first)
        ok('freeze again with the same seed', 'freeze', '--seed', SEED, '--output', again)
        files = tree(first)
        committed = git('ls-tree', '-r', '--name-only', revision, '--', FROZEN).decode().splitlines()
        if files != tree(again) or len(files) != 14 or files != {
                path.removeprefix(FROZEN + '/'): git('show', revision + ':' + path) for path in committed}:
            raise SystemExit('FAIL determinism: the two freezes and the committed files differ')
        passed.append('both fresh freezes match all 14 files at the committed frozen revision byte for byte')
        operator = (first / 'Operator.md').read_text(encoding='utf-8')
        if not all(text in operator for text in (
                'record.template', 'record.file', 'Do not include a "record" or "template" wrapper',
                'save_status.saved', 'save_status.errors', 'save_status.warnings', 'open_status.errors', 'open_status.warnings',
                'PropertyManager', 'Front (+X, +Y), Top (+X, -Z), and Right (-Z, +Y)',
                'Do not give this operator table or the request JSON to a rule or scorer')):
            raise SystemExit('FAIL operator instructions disagree with the handoff')
        passed.append('operator explains the unwrapped template, status fields, exact sketch coordinates and scorer isolation')
        ok('freeze with another seed', 'freeze', '--seed', 'check-seed-2', '--output', other)
        if (first / 'Split.json').read_bytes() == (other / 'Split.json').read_bytes():
            raise SystemExit('FAIL another seed gave the same split')
        refused('refreeze into an existing folder', 'output already exists', 'freeze', '--seed', 'check-seed-1', '--output', first)
        refused('bad seed', 'seed must be', 'freeze', '--seed', 'bad seed!', '--output', scratch / 'Bad')
        refused('reserved output name', 'reserved or excluded', 'freeze', '--seed', 'check-seed-1', '--output', scratch / 'holdout')

        split = first / 'Split.json'
        split_pin = frozen['split_sha256']
        if split_pin != pin(split) or set(frozen) != {'status', 'requests', 'split_sha256'}:
            raise SystemExit('FAIL freeze summary')
        base = requests(split)[0]
        good = scratch / 'Good.json'
        save_json(good, base)
        ok('check one request', 'check-request', good)

        def bad(name, expected, change):
            request = json.loads(json.dumps(base))
            change(request)
            path = scratch / 'BadRequest.json'
            save_json(path, request)
            refused('request: ' + name, expected, 'check-request', path)

        def profile(points):
            def change(request):
                request['part']['profile_mm'] = points
                request['planning'] = planning(points, request['part']['depth_mm'], request['part']['partner_depth_mm'])
            return change

        def depth(value):
            def change(request):
                request['part']['depth_mm'] = value
                request['planning'] = planning(request['part']['profile_mm'], value, request['part']['partner_depth_mm'])
                other = request['part']['partner_depth_mm']
                request['author_request'] = author_request(request['part'], (value, other) if request['save'].endswith('Source') else (other, value))
            return change
        bad('symmetric profile', 'symmetric', profile([[20, 10], [30, 10], [32, 20], [25, 28], [18, 20]]))
        bad('centroid on an axis', 'centroid must be at least 5 mm', profile([[-6, 20], [5, 18], [8, 28], [1, 35], [-7, 29]]))
        bad('thin wall', 'thin wall', profile([[10, 20], [50, 21], [51, 25], [30, 24.6], [11, 24]]))
        bad('origin inside', 'clear of the origin', profile([[-6, -5], [30, -4], [33, 20], [12, 30], [-5, 22]]))
        bad('self-crossing profile', 'not a simple closed polygon', profile([[10, 10], [30, 12], [12, 30], [31, 29], [20, 40]]))
        bad('clockwise profile', 'counterclockwise', profile(base['part']['profile_mm'][::-1]))
        bad('not a principal plane', 'sketch plane', lambda r: r['part'].update(sketch_plane='Plane1'))
        bad('reversal not a flag', 'reverse_direction', lambda r: r['part'].update(reverse_direction='yes'))
        bad('depths too close', 'differ by at least 3 mm', depth(base['part']['partner_depth_mm'] + 1))
        bad('depth reused from earlier evidence', 'repeats earlier evidence', depth(23.41 if abs(base['part']['partner_depth_mm'] - 23.41) >= 3 else 43.19))
        bad('planned volume changed', 'planned volume', lambda r: r['planning'].update(expected_volume_mm3=1.0))
        bad('acceptance arithmetic changed', 'acceptance arithmetic', lambda r: r['acceptance'].update(never=[]))
        bad('wrong expected world direction', 'build expectation', lambda r: r['build_expectation'].update(world_direction=[0, 0, 0]))
        bad('thin feature asked', 'single solid blind boss', lambda r: r['part']['feature'].update(thin_feature=True))
        bad('save name with an excluded word', 'invalid save name', lambda r: r.update(save='Dholdout1234Source'))

        captures = synthetic(split, scratch / 'Captures')
        clean = scratch / 'Empty'
        clean.mkdir()
        clear = scratch / 'Clear.json'
        save_json(clear, dict(status='complete', tokens=[]))

        def bind_args(path, value, folder, *, read_root=clean, exposure=clear, frozen_revision=revision):
            return ('bind', '--split', path, '--split-sha256', value, '--captures', folder,
                    '--frozen-revision', frozen_revision, '--read-root', read_root, '--exposure', exposure)

        def attempt(name, expected, prepare=None, *, pin_value=None, **options):
            home = scratch / ('Try' + str(len(passed)))
            shutil.copytree(first, home)
            folder = scratch / ('Cap' + str(len(passed)))
            shutil.copytree(captures, folder)
            value = (prepare(home, folder) if prepare else None) or pin_value or split_pin
            refused('bind: ' + name, expected, *bind_args(home / 'Split.json', value, folder, **options))
            if (home / 'Binding.json').exists():
                raise SystemExit('FAIL refused bind left a Binding.json')

        args = bind_args(split, split_pin, captures)
        for flag in ('--frozen-revision', '--read-root', '--exposure'):
            i = args.index(flag)
            code, out, err = run(*args[:i], *args[i + 2:])
            if code != 2 or flag not in err.splitlines()[-1] or (first / 'Binding.json').exists():
                raise SystemExit(f'FAIL bind did not require {flag}: {out or err}')
            passed.append(f'bind requires {flag}')

        def remove(home, folder):
            (folder / (base['save'] + '.SLDPRT')).unlink()

        def extra(home, folder):
            (folder / 'Notes.txt').write_text('x', encoding='utf-8')

        def request_changed(home, folder):
            path = home / 'Requests' / (base['save'] + '.json')
            path.write_bytes(path.read_bytes() + b' ')

        def split_changed(home, folder):
            path = home / 'Split.json'
            path.write_bytes(path.read_bytes().replace(b'"publication": false', b'"publication": true'))

        def change_split(change):
            def prepare(home, folder):
                path = home / 'Split.json'
                value = json.loads(path.read_bytes())
                change(value)
                save_json(path, value)
                return pin(path)
            return prepare

        def record(change, save=None):
            return lambda home, folder: edit(folder, save or base['save'], change)

        partner = base['partner']['save']
        attempt('missing save', 'missing save or record', remove)
        attempt('extra file', 'unexpected file', extra)
        attempt('changed request', 'request changed', request_changed)
        attempt('wrong split pin', 'split changed', None, pin_value='f' * 64)
        attempt('changed split', 'split changed', split_changed)
        attempt('changed split with a replacement pin', 'committed capture Split.json',
                change_split(lambda s: s.update(publication=True)))
        attempt('unknown commit', 'frozen revision is not a local commit', frozen_revision='f' * 40)
        attempt('duplicate request id with a replacement pin', 'duplicate request id',
                change_split(lambda s: s['cases'][0]['saves'].append(s['cases'][0]['saves'][0])))
        attempt('duplicate request file with a replacement pin', 'duplicate request file', change_split(
            lambda s: s['cases'][0]['saves'][1].update(request=s['cases'][0]['saves'][0]['request'].swapcase())))
        attempt('duplicate case with a replacement pin', 'duplicate case id',
                change_split(lambda s: s['cases'].append(s['cases'][0])))
        attempt('reserved source', 'marked reserved', record(lambda r: r.update(reserved=True)))
        def wrap(r):
            wrapper = {'record': {'template': dict(r)}}
            r.clear()
            r.update(wrapper)

        attempt('wrapped template instead of record contents', 'record fields differ', record(wrap))
        attempt('unhealthy save', 'open or save status', record(lambda r: r['save_status'].update(saved=False)))
        attempt('source hash differs', 'source hash differs', record(lambda r: r.update(source_sha256='0' * 64)))
        attempt('unhealthy open', 'open or save status', record(lambda r: r.update(open_status=dict(errors=0, warnings=1))))
        attempt('two bodies', 'not a single solid body', record(lambda r: r.update(native_body_count=2)))
        attempt('body count missing', 'native body counts missing', record(lambda r: r.update(native_body_count=None)))
        attempt('volume missing', 'volume or centre of mass missing', record(lambda r: r.update(volume_mm3=None)))
        attempt('centre missing', 'volume or centre of mass missing', record(lambda r: r.update(centre_of_mass_mm=[1.0, 2.0])))
        attempt('volume inconsistent', 'volume inconsistent', record(lambda r: r.update(volume_mm3=r['volume_mm3'] * 1.01)))
        attempt('parameters differ from request', 'parameters differ', record(lambda r: r['parameters'].update(depth_mm=r['parameters']['depth_mm'] + 0.5)))
        attempt('pair differs in more than depth', 'differ in more than depth', record(lambda r: r.update(solidworks_revision='other')))

        def shifted(index, delta):
            def change(r):
                r['centre_of_mass_mm'][index] += delta
            return change

        def both(index, delta):
            def prepare(home, folder):
                edit(folder, base['save'], shifted(index, delta))
                edit(folder, partner, shifted(index, delta))
            return prepare
        moving = max(range(3), key=lambda i: abs(PLANES[base['part']['sketch_plane']][i]))
        still = (moving + 1) % 3
        attempt('centre moves off one axis', 'exactly one axis', record(shifted(still, 0.5)))
        attempt('centre shift inconsistent', 'shift inconsistent', record(shifted(moving, 0.3)))
        attempt('centre off the profile centroid', 'profile centroid', both(still, 0.5))
        def all_positive_z(home, folder):
            for req in requests(split):
                c = req['part']['depth_mm'] / 2
                u, v = req['planning']['profile_centroid_mm']
                edit(folder, req['save'], lambda r: r.update(centre_of_mass_mm=[u, v, c]))

        def flip_cases(case_ids):
            def prepare(home, folder):
                for req in requests(split):
                    if req['case_id'] in case_ids:
                        axis = PLANES[req['part']['sketch_plane']].index(1)
                        edit(folder, req['save'], lambda r: r['centre_of_mass_mm'].__setitem__(axis, -r['centre_of_mass_mm'][axis]))
            return prepare

        attempt('all centres shift along +Z', 'not perpendicular', all_positive_z)
        attempt('duplicate measured direction on one plane', 'six measured directions are not distinct', flip_cases({base['case_id']}))
        same_plane = {r['case_id'] for r in requests(split) if r['part']['sketch_plane'] == base['part']['sketch_plane']}
        attempt('distinct directions but both signs swapped on one plane', 'built differently from the request', flip_cases(same_plane))
        attempt('synthetic and real mixed', 'mixed', record(lambda r: r.update(synthetic=False)))

        def duplicate(home, folder):
            raw = (folder / (base['save'] + '.SLDPRT')).read_bytes()
            (folder / (partner + '.SLDPRT')).write_bytes(raw)
            edit(folder, partner, lambda r: r.update(source_sha256=sha256(raw).hexdigest()))
        attempt('two saves are one file', 'same file', duplicate)
        part_hash = pin(captures / (base['save'] + '.SLDPRT'))
        exposure = scratch / 'Exposure.json'
        save_json(exposure, dict(status='complete', tokens=['sha256:' + part_hash]))
        attempt('part already exposed', 'already read or exposed', exposure=exposure)
        held = scratch / 'Held.json'
        save_json(held, dict(status='held', reason='synthetic held history', tokens=None))
        attempt('exposure history held', 'exposure history is held', exposure=held)
        no_tokens = scratch / 'NoTokens.json'
        save_json(no_tokens, dict(status='complete'))
        attempt('exposure history missing tokens', 'no token list', exposure=no_tokens)
        reads = scratch / 'Reads'
        (reads / 'Output' / part_hash.upper()).mkdir(parents=True)
        attempt('part already read into a nested hash folder', 'already read', read_root=reads)

        receipts = scratch / 'Receipts'
        (receipts / 'Output' / 'ByPathHash').mkdir(parents=True)
        receipt = receipts / 'Output' / 'ByPathHash' / 'receipt.json'
        save_json(receipt, dict(source='elsewhere.SLDPRT', sha256=part_hash.upper()))
        attempt('standalone reader receipt without an index', 'hash appears in receipt.json', read_root=receipts)
        indexes = scratch / 'Indexes'
        (indexes / 'Output').mkdir(parents=True)
        save_json(indexes / 'Output' / 'Documents.json', dict(documents={'elsewhere.SLDPRT': dict(sha256=part_hash)}))
        attempt('nested reader index without a receipt', 'hash appears in Documents.json', read_root=indexes)
        invalid = scratch / 'Invalid'
        invalid.mkdir()
        (invalid / 'receipt.json').write_text('{', encoding='utf-8')
        attempt('malformed reader receipt fails closed', 'Expecting property name', read_root=invalid)

        excluded = scratch / 'HoLdOuT'
        shutil.copytree(captures, excluded)
        refused('bind: excluded captures path', 'reserved or excluded', *bind_args(split, split_pin, excluded))

        alias = scratch / 'Alias'
        try:
            alias.symlink_to(excluded, target_is_directory=True)
        except OSError as error:
            if sys.platform != 'win32' or getattr(error, 'winerror', None) != 1314:
                raise
            print('SKIP symlink checks: Windows account lacks symlink privilege')
        else:
            refused('bind: captures link into a reserved path', 'reserved or excluded', *bind_args(split, split_pin, alias))

            def link_part(target):
                def prepare(home, folder):
                    path = folder / base['file']
                    path.unlink()
                    path.symlink_to(target)
                return prepare

            attempt('save link into a reserved path', 'reserved or excluded', link_part(excluded / base['file']))
            attempt('save link to a non-reserved path', 'redirected path', link_part(captures / base['file']))
            links = scratch / 'LinkedReads'
            links.mkdir()
            (links / 'Nested').symlink_to(receipts, target_is_directory=True)
            attempt('redirected reader receipt subtree', 'redirected path', read_root=links)

        twin = scratch / 'Twin'
        shutil.copytree(again, twin)
        bound = ok('bind synthetic captures', *bind_args(split, split_pin, captures))
        printed = json.dumps(bound)
        if set(bound) != {'status', 'saves', 'binding_sha256', 'frozen_revision'} or bound['status'] != 'bound_synthetic' or any(w in printed for w in ('Plane', 'direction', 'centre')):
            raise SystemExit('FAIL bind summary reveals more than its status and frozen revision')
        binding = json.loads((first / 'Binding.json').read_bytes())
        if (binding['synthetic'] is not True or binding['rule_run'] is not False or 'centre' in json.dumps(binding) or len(binding['saves']) != 12
                or bound['frozen_revision'] != revision or binding['split']['frozen_revision'] != revision):
            raise SystemExit('FAIL binding content')
        passed.append('binding is synthetic, records its committed frozen revision and discloses no measured values')
        refused('bind twice', 'already bound', *bind_args(split, split_pin, captures))
        ok('bind the identical twin split', *bind_args(twin / 'Split.json', split_pin, captures))
        if (twin / 'Binding.json').read_bytes() != (first / 'Binding.json').read_bytes():
            raise SystemExit('FAIL binding is not deterministic')
        passed.append('identical binding from an identical split')
    status = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--', 're/automation/InferenceGrid/Authoring/Independent/PrincipalBossDirection.py',
                             're/automation/InferenceGrid/Authoring/Independent/Bindings', 're/automation/Acceptance/PrincipalBossDirection'],
                            capture_output=True, text=True, check=True).stdout
    if status:
        raise SystemExit('FAIL the rule, its binding or its evidence changed')
    passed.append('rule, binding and evidence unchanged')
    for name in passed:
        print('PASS ' + name)
    print(f'{len(passed)} checks passed; synthetic records only, no capture, no rule run')


if __name__ == '__main__':
    main()
