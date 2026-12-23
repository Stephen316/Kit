# SPDX-License-Identifier: MIT
"""Freeze capture requests that could decide the held principal-plane boss direction rule, and bind returned captures once."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE.parents[2])]

from Records import digest
from RuleContract import pinned_bytes
from WorkingFiles import Hash

RULE_ID = 'principal-boss-direction-4'
KNOWLEDGE = ROOT / 're/automation/Acceptance/PrincipalBossDirection/Run/Knowledge.json'
BINDING = HERE / 'Bindings' / (RULE_ID + '.json')
EVIDENCE = ROOT / 're/automation/Acceptance'
PRIOR = EVIDENCE / 'PrincipalBossDirection'
FROZEN_SPLIT = EVIDENCE / 'PrincipalBossDirectionCapture' / 'Split.json'
PLANES = {'Front Plane': (0, 0, 1), 'Top Plane': (0, 1, 0), 'Right Plane': (1, 0, 0)}
TAGS = ('Source', 'EditedControl')
FORBIDDEN = re.compile(r'holdout|hidden|canary|v8|p05|revolve', re.I)
SEED = re.compile(r'[A-Za-z0-9._-]{1,64}\Z')
HEX = re.compile(r'[0-9a-f]{64}\Z')
SAVE = re.compile(r'D[0-9a-f]{10}(Source|EditedControl)\Z')
VOLUME_REL = 1e-5
CENTRE_MM = 2e-3
HEALTHY_OPEN = dict(errors=0, warnings=0)
HEALTHY_SAVE = dict(saved=True, errors=0, warnings=0)
FEATURE = dict(type='Extruded Boss/Base', start='Sketch Plane', end_condition='Blind', direction_2=False, thin_feature=False,
               draft=False, selected_contours=False, direction_reference='none', merge_result='not applicable (first and only body)')
PART = dict(application='SOLIDWORKS', template='the default Part template, millimetre units, no added annotations',
            features=['Sketch1', 'Boss-Extrude1'], configurations=['Default'],
            forbidden=['a second depth made by editing and re-saving a saved part (author every save fresh)', 'notes, annotations or notes folders',
                       'any feature other than Sketch1 and Boss-Extrude1', 'reference geometry, equations, design tables or extra configurations',
                       'opening the part in any reader, converter or tool other than SOLIDWORKS before it is bound'])
ACCEPTANCE = dict(method='two_depth_centre_shift', inputs=['volume_mm3', 'centre_of_mass_mm'],
                  statement=('A blind boss grows from its sketch plane only along its extrusion direction, so between the two saves of one case '
                             'the centre of mass moves along that direction by half the depth difference. Direction = unit(sign(V2 - V1) * (C2 - C1)), '
                             'where save 1 is Source and save 2 is EditedControl, V is the measured volume and C the measured centre of mass. '
                             'The result must be a unit principal axis: |C2 - C1| equals |d2 - d1| / 2 and the other two components are zero.'),
                  never=['sketch plane name', 'reverse direction flag', 'any reader or rule value', 'file name'],
                  tolerance=dict(volume_relative=VOLUME_REL, centre_mm=CENTRE_MM))
RECORD = dict(schema_version=1, save=None, case_id=None, synthetic=False, source_file=None, source_sha256=None, solidworks_revision=None,
              save_status=dict(saved=None, errors=None, warnings=None), open_status=dict(errors=None, warnings=None),
              native_body_count=None, surface_body_count=None, volume_mm3=None, centre_of_mass_mm=[None, None, None],
              parameters=dict(sketch_plane=None, reverse_direction=None, depth_mm=None, profile_mm=None))
PROGRAM = dict(
    status='no_existing_program',
    closest=dict(path='re/tooling/sw2026/ObserveEncoderRoundTrip.py', entry="phase() with operation 'author', started by "
                 're/solidworks/measurements/2026/SerialTen20261203/Run.py --author-phase',
                 fits=('authors a closed polygon from profile_m at two blind depths, each save fresh in one SOLIDWORKS process, '
                       'and records bodies, volume_m3, centre_of_mass_m, save_status and profile_m per save')),
    missing=["author() always selects the literal 'Front Plane'; the request's sketch_plane (Top Plane, Right Plane) cannot be given",
             'author() always passes Dir=False, the third FeatureExtrusion3 argument; the request\'s reverse_direction cannot be given',
             'phase() authors the module CASES; Run.py fills CASES from profile_m and two depths only, with no plane or reversal',
             'saves are measured in the live document and never reopened, so open errors and warnings are not recorded'],
    not_usable=[dict(program='P03 (SolidWorksAuthoring/SolidWorksCapture.cs, CaptureTools/Catalogue/SolidWorks/ValidateSolid.py)',
                     reason='has basis XY/YZ/XZ and direction 1/-1, but its profile is a width by height rectangle from the origin, symmetric about two axes'),
                dict(program='catalogue typed program (Catalogue/SolidWorks/Programs/BuildProgram.cs, ProgramProfile.cs)',
                     reason='rectangle profiles must start at the origin, circles are symmetric, and every extrude descriptor allows basis XY and direction 1 only'),
                dict(program='Catalogue/SolidWorks/Programs/FeatureInsertProgram.cs',
                     reason='polyline_sketch takes any datum plane and points, but FeatureExtrusion3 is not a reviewed insert member and the envelope requires basis XY and direction 1')])


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def dump(value):
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + '\n'


def create(path, text):
    # Every output is new; exclusive creation needs no replacement and fails closed on any rerun.
    with path.open('x', encoding='utf-8', newline='\n') as out:
        out.write(text)
        out.flush()


def load(path):
    from RuleContract import load as strict
    return strict(path.read_bytes())


def clean(path):
    require(not FORBIDDEN.search(str(path)), 'path names a reserved or excluded source: ' + path.name)
    return path


def checked_path(path, *, strict=True, reserved=True):
    original = Path(path).absolute()
    if reserved:
        clean(original)
    resolved = original.resolve(strict=strict)
    if reserved:
        clean(resolved)
    require(resolved == original and not any(p.is_symlink() or p.is_junction() for p in (original, *original.parents)),
            'redirected path: ' + original.name)
    return resolved


def draw(seed, label):
    return int.from_bytes(sha256((seed + '\0' + label).encode()).digest()[:8], 'big') / 2 ** 64


# Geometry of a closed profile in its own sketch coordinates, millimetres.

def shape(points):
    edges = list(zip(points, points[1:] + points[:1]))
    weights = [a[0] * b[1] - b[0] * a[1] for a, b in edges]
    area = math.fsum(weights) / 2
    centre = [math.fsum((a[i] + b[i]) * w for (a, b), w in zip(edges, weights)) / (6 * area) for i in (0, 1)]
    return area, centre


def crosses(p, q, r, s):
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return side(p, q, r) * side(p, q, s) <= 0 and side(r, s, p) * side(r, s, q) <= 0


def distance(point, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(point[0] - a[0] - t * dx, point[1] - a[1] - t * dy)


def inside(point, points):
    edges = list(zip(points, points[1:] + points[:1]))
    return sum((a[1] > point[1]) != (b[1] > point[1]) and point[0] < a[0] + (point[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
               for a, b in edges) % 2 == 1


def mismatch(points, move):
    return max(min(math.dist(move(p), q) for q in points) for p in points)


def symmetry_margin(points, centre):
    """Smallest vertex mismatch under any mirror line through the centroid or any rotation about it."""
    edges = list(zip(points, points[1:] + points[:1]))
    axes = [(p[0] - centre[0], p[1] - centre[1]) for p in points] + [((a[0] + b[0]) / 2 - centre[0], (a[1] + b[1]) / 2 - centre[1]) for a, b in edges]
    margins = []
    for ax, ay in axes:
        length = math.hypot(ax, ay)
        ux, uy = ax / length, ay / length

        def mirror(p, ux=ux, uy=uy):
            dx, dy = p[0] - centre[0], p[1] - centre[1]
            along = dx * ux + dy * uy
            return (centre[0] + 2 * along * ux - dx, centre[1] + 2 * along * uy - dy)
        margins.append(mismatch(points, mirror))
    for k in range(2, len(points) + 1):
        c, s = math.cos(2 * math.pi / k), math.sin(2 * math.pi / k)
        margins.append(mismatch(points, lambda p: (centre[0] + c * (p[0] - centre[0]) - s * (p[1] - centre[1]),
                                                   centre[1] + s * (p[0] - centre[0]) + c * (p[1] - centre[1]))))
    return min(margins)


def check_profile(points):
    require(isinstance(points, list) and 5 <= len(points) <= 8
            and all(isinstance(p, list) and len(p) == 2 and all(number(v) for v in p) for p in points), 'profile must be 5 to 8 points [u, v] in mm')
    points = [tuple(float(v) for v in p) for p in points]
    edges = list(zip(points, points[1:] + points[:1]))
    require(min(math.dist(a, b) for a, b in edges) >= 2, 'profile has an edge shorter than 2 mm')
    require(not any(crosses(*edges[i], *edges[j]) for i in range(len(edges)) for j in range(i + 2, len(edges)) if (i, j) != (0, len(edges) - 1)),
            'profile is not a simple closed polygon')
    area, centre = shape(points)
    require(area >= 100, 'profile must run counterclockwise and enclose at least 100 mm2')
    require(min(abs(centre[0]), abs(centre[1])) >= 5, 'profile centroid must be at least 5 mm from the origin in both sketch directions')
    require(abs(abs(centre[0]) - abs(centre[1])) >= 1, 'profile centroid must differ by at least 1 mm between the two sketch directions')
    require(not inside((0.0, 0.0), points) and min(distance((0.0, 0.0), a, b) for a, b in edges) >= 3, 'profile must stay at least 3 mm clear of the origin')
    require(min(distance(centre, a, b) for a, b in edges) >= 3, 'profile is a thin wall: an edge passes within 3 mm of its centroid')
    require(symmetry_margin(points, centre) >= 1, 'profile is symmetric about an axis or under a rotation')
    return area, centre


def planning(points, depth, partner):
    area, centre = shape([tuple(p) for p in points])
    return dict(area_mm2=round(area, 6), expected_volume_mm3=round(area * depth, 6), profile_centroid_mm=[round(v, 6) for v in centre],
                centre_distance_from_sketch_plane_mm=round(depth / 2, 6), centre_shift_to_partner_mm=round(abs(partner - depth) / 2, 6))


def author_request(part, depths):
    """The closest program's own request, plus the two fields it cannot read yet."""
    return dict(profile_m=[[u / 1000, v / 1000] for u, v in part['profile_mm']], source_depth_mm=depths[0], edited_depth_mm=depths[1],
                sketch_plane=part['sketch_plane'], reverse_direction=part['reverse_direction'], fields_it_cannot_read=['sketch_plane', 'reverse_direction'])


def build_expectation(part):
    plane, reverse = part['sketch_plane'], part['reverse_direction']
    # Prior native builds constrain the request, not the measured answer.
    case = {'Top Plane': ('010', '014'), 'Right Plane': ('018', '022')}.get(plane)
    evidence = ('re/NativePlacement2026/Receipts/solidworks-' + case[reverse] + '.json' if case else
                're/automation/Acceptance/PrincipalBossDirection/Run/Training.json')
    return dict(world_direction=[(-1 if reverse else 1) * v for v in PLANES[plane]], evidence=evidence)


def check_request(request):
    """Structure, scope and geometry of one request; the frozen split pins the rest."""
    require(isinstance(request, dict) and request.get('kind') == 'principal-boss-direction-capture-request'
            and request.get('schema_version') == 1 and request.get('rule_id') == RULE_ID, 'not a principal boss direction capture request')
    save, part = request.get('save'), request.get('part')
    require(isinstance(save, str) and SAVE.fullmatch(save) and request.get('file') == save + '.SLDPRT' and not FORBIDDEN.search(save), 'invalid save name')
    tag = 'Source' if save.endswith('Source') else 'EditedControl'
    partner = save.removesuffix(tag) + TAGS[tag == 'Source']
    require(isinstance(request.get('case_id'), str) and re.fullmatch(r'[0-9a-f]{16}', request['case_id']) and request['case_id'][:10] == save[1:11] and request.get('partner') == dict(save=partner, file=partner + '.SLDPRT'), 'invalid case or partner')
    require(request.get('role') == 'validation', 'requests are validation only')
    require(isinstance(part, dict) and part.get('sketch_plane') in PLANES, 'sketch plane must be Front Plane, Top Plane or Right Plane')
    require(type(part.get('reverse_direction')) is bool, 'reverse_direction must be true or false')
    depth, other = part.get('depth_mm'), part.get('partner_depth_mm')
    require(number(depth) and number(other) and 2 <= depth <= 60 and 2 <= other <= 60, 'depths must be between 2 and 60 mm')
    require(abs(depth - other) >= 3, 'the two depths of a case must differ by at least 3 mm')
    check_profile(part.get('profile_mm'))
    require({k: v for k, v in part.items() if k not in ('sketch_plane', 'reverse_direction', 'depth_mm', 'partner_depth_mm', 'profile_mm', 'feature')} == PART
            and part.get('feature') == FEATURE, 'part scope differs from a single solid blind boss')
    require(request.get('planning') == planning(part['profile_mm'], depth, other), 'planned volume or centroid does not follow from the profile')
    depths = (depth, other) if save.endswith('Source') else (other, depth)
    require(request.get('author_request') == author_request(part, depths), 'author request differs from the part')
    if 'build_expectation' in request:
        require(request['build_expectation'] == build_expectation(part), 'build expectation differs from earlier evidence')
    require(request.get('acceptance') == ACCEPTANCE and request.get('capture_program') == PROGRAM, 'acceptance arithmetic or capture program changed')
    require(request.get('record') == dict(file=save + '.json', template=dict(RECORD, save=save, case_id=request['case_id'], source_file=request['file'])),
            'record template changed')
    require(request.get('capture_authorized') is False and request.get('native_acceptance') == 'not_established', 'request claims authorization or acceptance')
    return request


# Values already seen by this rule: depths, profiles and every other number of its earlier measurements.

def prior_values():
    splits, measurements, values = [], {}, set()
    for path in sorted(PRIOR.rglob('Split.json')):
        splits.append(dict(path=path.relative_to(ROOT).as_posix(), sha256=Hash(path)))
        split = load(path)
        for role in ('training', 'regression', 'validation'):
            for case in split.get(role, []):
                measurements[case['measurement']['path']] = case['measurement']['sha256']

    def walk(value):
        if isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)
        elif number(value):
            for scaled in (value, value * 1000):
                if 0 < abs(scaled) < 1000 and abs(scaled * 100 - round(scaled * 100)) < 1e-6:
                    values.add(round(abs(scaled), 2))
    for path, pin in sorted(measurements.items()):
        walk(json.loads(pinned_bytes(path, pin, ROOT)))
    require(splits and measurements, 'earlier principal boss direction evidence is missing')
    return dict(splits=splits, measurements=len(measurements), values=len(values)), values


def plan_checks(requests, prior):
    cases = {}
    for request in requests:
        cases.setdefault(request['case_id'], {})[request['save'].removeprefix('D' + request['case_id'][:10])] = request
    require(len(requests) == 12 and len(cases) == 6 and all(set(c) == set(TAGS) for c in cases.values()), 'exactly six cases of two saves each are required')
    combos, directions, used = [], [], []
    for case in cases.values():
        first, second = (case[t]['part'] for t in TAGS)
        require({k: v for k, v in first.items() if k not in ('depth_mm', 'partner_depth_mm')} == {k: v for k, v in second.items() if k not in ('depth_mm', 'partner_depth_mm')}
                and first['depth_mm'] == second['partner_depth_mm'] and second['depth_mm'] == first['partner_depth_mm'], 'the saves of a case differ in more than depth')
        combos.append((first['sketch_plane'], first['reverse_direction']))
        sign = -1 if first['reverse_direction'] else 1
        directions.append(tuple(sign * v for v in PLANES[first['sketch_plane']]))
        used += [first['depth_mm'], second['depth_mm'], *(abs(v) for p in first['profile_mm'] for v in p)]
    require(len(set(combos)) == 6, 'every plane must appear once normal and once reversed')
    require(len(set(directions)) == 6, 'the six planned directions are not all distinct')
    constant = max(directions.count(d) for d in directions)
    normal = sum(d == PLANES[plane] for d, (plane, _) in zip(directions, combos))
    require(constant == 1 and normal == 3, 'a constant answer or the plane normal alone could fit every case')
    require(len(set(round(v, 2) for v in used)) == len(used), 'a depth or profile value is used twice in the plan')
    reused = sorted(v for v in used if round(v, 2) in prior)
    require(not reused, 'a depth or profile value repeats earlier evidence of this rule')
    areas = [round(shape([tuple(p) for p in c['Source']['part']['profile_mm']])[0], 2) for c in cases.values()]
    require(len(set(areas)) == 6, 'two cases share a profile area')
    return dict(cases=6, saves=12, distinct_directions=6, best_constant_answer_fits=f'{constant} of 6', plane_normal_fits=f'{normal} of 6',
                distinct_values=len(used), values_repeating_earlier_evidence=0, distinct_profile_areas=6)


def check_one(path):
    request = check_request(load(checked_path(path)))
    _, prior = prior_values()
    part = request['part']
    values = [part['depth_mm'], part['partner_depth_mm'], *(abs(v) for p in part['profile_mm'] for v in p)]
    require(not any(round(v, 2) in prior for v in values), 'a depth or profile value repeats earlier evidence of this rule')
    return dict(status='valid')


def rule_state():
    knowledge = load(KNOWLEDGE)
    implementation = knowledge['implementation']
    current = [dict(path=e['path'], sha256=Hash(ROOT / e['path'])) for e in implementation]
    rule = sha256(json.dumps(implementation, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(knowledge['rule_id'] == RULE_ID and current == implementation and rule == knowledge['rule_sha256'], 'rule implementation differs from its recorded run')
    from RunPrincipalBossDirection import READER_REV
    require(READER_REV == knowledge['reader_revision'], 'reader revision differs from the rule record')
    return dict(rule_id=RULE_ID, rule_sha256=rule, implementation=implementation, reader_revision=READER_REV,
                rule_binding=dict(path=BINDING.relative_to(ROOT).as_posix(), sha256=Hash(BINDING)))


def design(seed, index, attempt, plane, reverse, taken, prior):
    r = lambda name: draw(seed, f'{index}.{attempt}.{name}')
    count = 5 + int(r('n') * 3)
    centre = [(1 if r('su') < .5 else -1) * (16 + 14 * r('cu')), (1 if r('sv') < .5 else -1) * (16 + 14 * r('cv'))]
    turn = r('a') * 2 * math.pi
    points = []
    for i in range(count):
        angle = turn + 2 * math.pi * (i + (r(f'j{i}') - .5) * .5) / count
        radius = 6 + 6 * r(f'r{i}')
        points.append([round(centre[0] + radius * math.cos(angle), 2) + 0.0, round(centre[1] + radius * math.sin(angle), 2) + 0.0])
    depths = [round(5 + 35 * r('d1'), 2), round(5 + 35 * r('d2'), 2)]
    check_profile(points)
    require(abs(depths[0] - depths[1]) >= 4, 'depths too close')
    values = [*depths, *(abs(v) for p in points for v in p)]
    require(len(set(values)) == len(values) and not (set(values) & (taken | prior)), 'value reused')
    return dict(sketch_plane=plane, reverse_direction=reverse, profile_mm=points), depths


def build(seed, prior):
    plans, taken = [], set()
    for index, (plane, reverse) in enumerate((p, r) for p in PLANES for r in (False, True)):
        for attempt in range(1000):
            try:
                part, depths = design(seed, index, attempt, plane, reverse, taken, prior)
                break
            except ValueError:
                continue
        else:
            raise ValueError('no valid design for case ' + str(index))
        taken.update([*depths, *(abs(v) for p in part['profile_mm'] for v in p)])
        case_id = digest(dict(seed=seed, index=index, part=part, depths=depths))[:16]
        plans.append((case_id, part, depths))
    requests = []
    for case_id, part, depths in sorted(plans, key=lambda plan: plan[0]):
        for tag, depth, other in zip(TAGS, depths, depths[::-1]):
            save = 'D' + case_id[:10] + tag
            partner = 'D' + case_id[:10] + TAGS[tag == 'Source']
            body = dict(part, depth_mm=depth, partner_depth_mm=other, feature=FEATURE, **PART)
            requests.append(dict(kind='principal-boss-direction-capture-request', schema_version=1, rule_id=RULE_ID, seed=seed, role='validation',
                                 case_id=case_id, save=save, file=save + '.SLDPRT', partner=dict(save=partner, file=partner + '.SLDPRT'),
                                 part=body, planning=planning(part['profile_mm'], depth, other),
                                 build_expectation=build_expectation(part),
                                 record=dict(file=save + '.json', template=dict(RECORD, save=save, case_id=case_id, source_file=save + '.SLDPRT')),
                                 author_request=author_request(part, depths), acceptance=ACCEPTANCE, capture_program=PROGRAM, capture_authorized=False, native_acceptance='not_established'))
    return [check_request(r) for r in requests]


def operator(requests, split_sha):
    rows = ['| # | File to save | Sketch plane | Reverse direction | Depth (mm) | Profile |', '|---|---|---|---|---|---|']
    profiles, letters = [], {}
    for row, request in enumerate(requests, 1):
        part = request['part']
        letter = letters.setdefault(request['case_id'], chr(ord('A') + len(letters)))
        if len(profiles) < len(letters):
            points = ', '.join(f'({u:.2f}, {v:.2f})' for u, v in part['profile_mm'])
            profiles.append(f'- Profile {letter} (case {request["case_id"]}): {points}')
        rows.append(f'| {row} | {request["file"]} | {part["sketch_plane"]} | {"Yes" if part["reverse_direction"] else "No"} | {part["depth_mm"]:.2f} | {letter} |')
    return '\n'.join([
        '# Capture instructions: principal-plane boss direction', '',
        'You make 12 SOLIDWORKS parts on Windows and measure each one. Nothing here runs the rule or any reader. '
        'Do not open the parts with anything except SOLIDWORKS.', '',
        f'Frozen split SHA-256: {split_sha}', '',
        '## For each row', '',
        '1. Start a new part from the default Part template (millimetres). Add nothing else: no notes, annotations, configurations or equations.',
        '2. Select the sketch plane in the row and start a 2D sketch. Draw one closed polygon through the profile points in order '
        'with the Line tool, then close it back to the first point. In Edit Sketch, select each vertex and use the point '
        'PropertyManager X and Y fields to set its signed sketch-local coordinates in mm to both decimal places; do not place by eye. '
        'Remove unintended automatic relations if they prevent exact placement. Recheck all vertices, then exit the sketch (Sketch1).',
        '3. Extruded Boss/Base on Sketch1: Blind, the depth in the row, Reverse Direction ticked only when the row says Yes. '
        'No Direction 2, no thin feature, no draft (Boss-Extrude1).',
        '4. Save As the file name in the row. Record save_status.saved (true on success), save_status.errors and save_status.warnings '
        '(both 0 for a healthy save); then close the part. Make every row as a new part; never edit a saved part to make the other depth.',
        '5. Reopen the saved file. Record open_status.errors and open_status.warnings (both must be 0). Check the plane, depth and reversal. '
        'In Edit Sketch, select each vertex again and read its signed X and Y from the point PropertyManager in profile order; '
        'exit without saving changes. Do not copy the planned points as readback.',
        '6. Mass Properties (mm, at least 4 decimals): number of solid bodies, number of surface bodies, volume (mm3) and centre of mass X, Y, Z (mm).',
        '7. In PowerShell: Get-FileHash -Algorithm SHA256 FILE. Write the lower-case hash.',
        '8. Save only the object at record.template from Requests/<save>.json as record.file (<save>.json) next to the part. '
        'Do not include a "record" or "template" wrapper. Fill every null. '
        'Keep "synthetic": false. Put the values you read back from the reopened part under "parameters"; '
        'solidworks_revision is the version shown in Help > About SOLIDWORKS.', '',
        'Return one folder holding exactly the 12 .SLDPRT files and their 12 .json records, nothing else. Do not rename files. '
        'The folder path must not contain the words holdout, hidden, canary, V8, P05 or revolve.', '',
        'The sketch-local +X and +Y axes in world coordinates are Front (+X, +Y), Top (+X, -Z), and Right (-Z, +Y). '
        'See re/solidworks/records/Resolvedfeatures.md, sections 2 and 7. Use the sketch fields, not the screen or world axes, for point entry.', '',
        'Do not give this operator table or the request JSON to a rule or scorer.', '',
        '## The 12 saves', '', *rows, '', '## Profiles (sketch X, Y in mm)', '', *profiles, '',
        'Each profile is used by the two saves of one case only; the two saves differ only in depth.', ''])


def freeze(seed, output):
    require(isinstance(seed, str) and SEED.fullmatch(seed), 'seed must be 1 to 64 letters, digits, dot, dash or underscore')
    output = checked_path(output, strict=False)
    require(not output.exists(), 'output already exists: requests are frozen only once, into a new folder')
    rule = rule_state()
    evidence, prior = prior_values()
    requests = build(seed, prior)
    checks = plan_checks(requests, prior)
    output.mkdir(parents=True)
    (output / 'Requests').mkdir()
    cases = {}
    for request in requests:
        path = output / 'Requests' / (request['save'] + '.json')
        create(path, dump(request))
        cases.setdefault(request['case_id'], []).append(dict(save=request['save'], request=path.relative_to(output).as_posix(), request_sha256=Hash(path)))
    split = dict(kind='principal-boss-direction-capture-split', schema_version=1, seed=seed, **rule,
                 generator=dict(path=Path(__file__).resolve().relative_to(ROOT).as_posix(), sha256=Hash(Path(__file__).resolve())),
                 roles=dict(validation=sorted(cases)), cases=[dict(case_id=k, role='validation', saves=v) for k, v in sorted(cases.items())],
                 lineage=dict(validation='new SOLIDWORKS saves requested by DirectionCaptureRequests.py from the recorded seed; no part existed when this split '
                              'was frozen; no depth or profile value repeats earlier evidence of this rule'),
                 prior_evidence=evidence, plan_checks=checks, capture_program=PROGRAM, status='frozen_before_capture',
                 capture_authorized=False, publication=False, native_acceptance='not_established')
    create(output / 'Split.json', dump(split))
    split_sha = Hash(output / 'Split.json')
    create(output / 'Operator.md', operator(requests, split_sha))
    return dict(status='frozen', requests=len(requests), split_sha256=split_sha)


# Binding returned captures: hashes and consistency only. No part is parsed and no rule runs.

def reader_sources(root, hashes):
    def fail(error):
        raise error

    for folder, dirs, files in root.walk(on_error=fail):
        require(not hashes.intersection(n.lower() for n in dirs), 'a part was already read: it has a reader output folder')
        for name in sorted(dirs + files):
            path = folder / name
            require(not path.is_symlink() and not path.is_junction(), 'redirected path: ' + name)
            if name.lower() in ('documents.json', 'receipt.json'):
                yield checked_path(path)


def exposed(hashes, read_roots, exposure, captures):
    def scan(path, content):
        content = content.lower()
        require(not any(h in content for h in hashes), 'a part was already read or exposed: its hash appears in ' + path.name)

    value = load(exposure)
    require(isinstance(value, dict) and value.get('status') == 'complete', 'exposure history is held or incomplete')
    require(isinstance(value.get('tokens'), list) and all(isinstance(t, str) for t in value['tokens']), 'exposure history has no token list')
    scan(exposure, json.dumps(value))
    count = 1
    for root in read_roots:
        require(root.is_dir(), 'read root is not a folder')
        require(root.name.lower() not in hashes, 'a part was already read: it has a reader output folder')
        for path in reader_sources(root, hashes):
            require(path.is_file(), 'reader index or receipt is not a file: ' + path.name)
            value = load(path)
            require(isinstance(value, dict), 'reader index or receipt is not an object: ' + path.name)
            scan(path, json.dumps(value))
            count += 1
    # Acceptance JSON is metadata. Capture records name their own hashes.
    for path in sorted(EVIDENCE.rglob('*.json')):
        if not path.is_relative_to(captures):
            path = checked_path(path, reserved=False)
            scan(path, path.read_text(encoding='utf-8'))
            count += 1
    return count


def same(a, b):
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if number(a) and number(b):
        return math.isclose(a, b, abs_tol=1e-6)
    return type(a) is type(b) and a == b


def check_record(record, request, part_sha):
    require(set(record) == set(RECORD), 'record fields differ from the request template: ' + request['save'])
    require(record['schema_version'] == 1 and record['save'] == request['save'] and record['case_id'] == request['case_id']
            and record['source_file'] == request['file'], 'record names another save: ' + request['save'])
    require(type(record['synthetic']) is bool, 'record synthetic flag missing: ' + request['save'])
    require(record['source_sha256'] == part_sha, 'record source hash differs from the returned part: ' + request['save'])
    require(isinstance(record['solidworks_revision'], str) and record['solidworks_revision'].strip(), 'SOLIDWORKS revision missing: ' + request['save'])
    require(record['open_status'] == HEALTHY_OPEN and record['save_status'] == HEALTHY_SAVE, 'open or save status missing or not healthy: ' + request['save'])
    require(type(record['native_body_count']) is int and type(record['surface_body_count']) is int, 'native body counts missing: ' + request['save'])
    require(record['native_body_count'] == 1 and record['surface_body_count'] == 0, 'not a single solid body: ' + request['save'])
    centre = record['centre_of_mass_mm']
    require(number(record['volume_mm3']) and record['volume_mm3'] > 0 and isinstance(centre, list) and len(centre) == 3
            and all(number(v) for v in centre), 'volume or centre of mass missing: ' + request['save'])
    part, read = request['part'], record['parameters']
    require(isinstance(read, dict) and set(read) == set(RECORD['parameters']), 'parameters missing: ' + request['save'])
    require(all(same(read[k], part[k]) for k in read), 'parameters differ from the request: ' + request['save'])
    expected = request['planning']['expected_volume_mm3']
    require(math.isclose(record['volume_mm3'], expected, rel_tol=VOLUME_REL), 'volume inconsistent with the profile and depth: ' + request['save'])


def check_pair(first, second, a, b):
    """Return the direction from measured volumes and centres, subject to the pair consistency checks."""
    name = first['case_id']
    near = lambda x, y: math.isclose(x, y, rel_tol=0, abs_tol=CENTRE_MM)
    require(all(same(a['parameters'][k], b['parameters'][k]) for k in a['parameters'] if k != 'depth_mm')
            and not same(a['parameters']['depth_mm'], b['parameters']['depth_mm']) and a['solidworks_revision'] == b['solidworks_revision'], 'the two saves differ in more than depth: case ' + name)
    d1, d2 = first['part']['depth_mm'], second['part']['depth_mm']
    c1, c2 = a['centre_of_mass_mm'], b['centre_of_mass_mm']
    moved = [i for i in range(3) if not near(c1[i], c2[i])]
    require(len(moved) == 1, 'centres of mass do not move along exactly one axis: case ' + name)
    axis, = moved
    require(PLANES[first['part']['sketch_plane']][axis] != 0,
            'centre of mass shift is not perpendicular to the requested sketch plane: case ' + name)
    rest = [i for i in range(3) if i != axis]
    require(near(abs(c2[axis] - c1[axis]), abs(d2 - d1) / 2) and near(abs(c1[axis]), d1 / 2) and near(abs(c2[axis]), d2 / 2),
            'centre of mass shift inconsistent with the depths: case ' + name)
    require((b['volume_mm3'] - a['volume_mm3']) * (d2 - d1) > 0, 'volume change inconsistent with the depths: case ' + name)
    centroid = sorted(abs(v) for v in first['planning']['profile_centroid_mm'])
    require(all(near(x, y) for x, y in zip(sorted(abs(c1[i]) for i in rest), centroid)), 'centre of mass inconsistent with the profile centroid: case ' + name)

    sign = math.copysign(1, (b['volume_mm3'] - a['volume_mm3']) * (c2[axis] - c1[axis]))
    return tuple(int(sign) if i == axis else 0 for i in range(3))


def check_roster(cases):
    ids = [case['case_id'] for case in cases]
    require(len(ids) == len(set(ids)), 'duplicate case id in split')
    entries = [entry for case in cases for entry in case['saves']]
    require(len({e['save'] for e in entries}) == len(entries), 'duplicate request id in split')
    require(len({e['request'].casefold() for e in entries}) == len(entries), 'duplicate request file in split')
    require(len(cases) == 6 and all(len(case['saves']) == 2 for case in cases), 'expected six cases of two saves each')


def check_frozen_pin(revision, split_bytes):
    require(re.fullmatch(r'[0-9a-f]{40}', revision), 'frozen revision must be the full commit id recorded before capture')
    git = ['git', '-C', str(ROOT)]
    kind = subprocess.run([*git, 'cat-file', '-t', revision], capture_output=True)
    require(kind.returncode == 0 and kind.stdout.strip() == b'commit', 'frozen revision is not a local commit')
    blob = subprocess.run([*git, 'cat-file', 'blob', revision + ':' + FROZEN_SPLIT.relative_to(ROOT).as_posix()], capture_output=True)
    require(blob.returncode == 0, 'frozen revision has no committed capture Split.json')
    require(blob.stdout == split_bytes, 'split differs from the committed capture Split.json at the frozen revision')


def bind(split_path, split_pin, revision, captures, read_roots, exposure):
    from RuleContract import load as strict

    split_path = checked_path(split_path)
    captures = checked_path(captures)
    exposure = checked_path(exposure)
    read_roots = tuple(checked_path(root) for root in read_roots)
    require(captures.is_dir(), 'captures is not a folder')
    require(isinstance(split_pin, str) and HEX.fullmatch(split_pin), 'split pin must be a SHA-256')
    require(split_path.is_file(), 'split changed or missing')
    raw = split_path.read_bytes()
    require(sha256(raw).hexdigest() == split_pin, 'split changed or missing')
    home = split_path.parent
    split = strict(raw)
    require(split.get('kind') == 'principal-boss-direction-capture-split' and split.get('status') == 'frozen_before_capture', 'not a frozen capture split')
    check_roster(split['cases'])
    check_frozen_pin(revision, raw)
    target = checked_path(home / 'Binding.json', strict=False)
    require(not target.exists(), 'captures are already bound to this split')
    rule = rule_state()
    require(all(split[k] == v for k, v in rule.items()), 'rule changed since the split was frozen')
    requests = {}
    for case in split['cases']:
        for entry in case['saves']:
            require(SAVE.fullmatch(entry['save']) and entry['request'] == 'Requests/' + entry['save'] + '.json', 'invalid request path')
            path = checked_path(home / entry['request'])
            require(path.is_file() and Hash(path) == entry['request_sha256'], 'request changed or missing: ' + entry['save'])
            request = check_request(load(path))
            require(request['save'] == entry['save'] and request['case_id'] == case['case_id'] and request['seed'] == split['seed'], 'request moved: ' + entry['save'])
            requests[request['save']] = request
    _, prior = prior_values()
    require(plan_checks(list(requests.values()), prior) == split['plan_checks'], 'plan checks differ from the frozen split')
    present = {p.name for p in captures.iterdir()}
    wanted = {r['file'] for r in requests.values()} | {r['record']['file'] for r in requests.values()}
    require(not wanted - present, 'missing save or record: ' + ', '.join(sorted(wanted - present)))
    require(not present - wanted, 'unexpected file in captures: ' + ', '.join(sorted(present - wanted)))
    paths = {name: checked_path(captures / name) for name in sorted(wanted)}
    hashes, records = {}, {}
    for save, request in sorted(requests.items()):
        part, raw = paths[request['file']], paths[request['record']['file']]
        require(part.is_file() and raw.is_file(), 'save or record is not a file: ' + save)
        records[save] = load(raw)
        require(isinstance(records[save], dict) and not records[save].get('reserved'), 'source is marked reserved: ' + save)
        hashes[save] = Hash(part)
        check_record(records[save], request, hashes[save])
    require(len(set(hashes.values())) == 12, 'two saves are the same file')
    synthetic = {r['synthetic'] for r in records.values()}
    require(len(synthetic) == 1, 'synthetic and real records are mixed')
    measured, mismatches = set(), []
    for case in split['cases']:
        first, second = (requests['D' + case['case_id'][:10] + t] for t in TAGS)
        direction = check_pair(first, second, records[first['save']], records[second['save']])
        measured.add(direction)
        expected = first.get('build_expectation')
        if expected and direction != tuple(expected['world_direction']):
            mismatches.append(first['case_id'])
    problems = []
    if len(measured) != 6:
        problems.append('the six measured directions are not distinct')
    if mismatches:
        problems.append('built differently from the request: case ' + ', '.join(mismatches))
    require(not problems, '; '.join(problems))
    scanned = exposed(set(hashes.values()), read_roots, exposure, captures)
    synthetic, = synthetic
    binding = dict(kind='principal-boss-direction-capture-binding', schema_version=1, rule_id=RULE_ID, rule_sha256=rule['rule_sha256'],
                   reader_revision=rule['reader_revision'], split=dict(path='Split.json', sha256=split_pin, frozen_revision=revision), synthetic=synthetic,
                   saves=[dict(save=s, case_id=r['case_id'], request_sha256=next(e['request_sha256'] for c in split['cases'] for e in c['saves'] if e['save'] == s),
                               source_file=r['file'], source_sha256=hashes[s], record_file=r['record']['file'], record_sha256=Hash(paths[r['record']['file']]))
                          for s, r in sorted(requests.items())],
                   exposure_sources_scanned=scanned, rule_run=False, part_parsed=False,
                   status='bound_synthetic' if synthetic else 'bound', capture_authorized=False, native_acceptance='not_established')
    create(target, dump(binding))
    return dict(status=binding['status'], saves=12, binding_sha256=Hash(target), frozen_revision=revision)


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    first = commands.add_parser('freeze', help='write 12 requests, a frozen split and operator instructions into a new folder')
    first.add_argument('--seed', required=True)
    first.add_argument('--output', type=Path, required=True)
    second = commands.add_parser('bind', help='bind returned captures to the frozen split exactly once')
    second.add_argument('--split', type=Path, required=True)
    second.add_argument('--split-sha256', required=True)
    second.add_argument('--frozen-revision', required=True, help='full commit id containing the capture Split.json, recorded before capture')
    second.add_argument('--captures', type=Path, required=True)
    second.add_argument('--read-root', type=Path, action='append', required=True, help='reader output root; repeat for each root in scope')
    second.add_argument('--exposure', type=Path, required=True, help='complete exposure JSON with a token list')
    third = commands.add_parser('check-request', help='check one request file')
    third.add_argument('request', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'freeze':
            result = freeze(args.seed, args.output)
        elif args.command == 'bind':
            result = bind(args.split, args.split_sha256, args.frozen_revision, args.captures, args.read_root, args.exposure)
        else:
            result = check_one(args.request)
    except (ValueError, KeyError, TypeError, OSError) as error:
        reason = 'missing field ' + str(error) if isinstance(error, KeyError) else str(error) or type(error).__name__
        print('refused: ' + reason, file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
