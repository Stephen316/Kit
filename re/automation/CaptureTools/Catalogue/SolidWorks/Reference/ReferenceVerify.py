from hashlib import sha256
from json import loads
from itertools import permutations
from math import isclose, isfinite, sqrt
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.Reference.ReferenceCases import CheckManifest
from CaptureTools.Catalogue.SolidWorks.Reference.ReferenceExpect import ReferenceExpect


def require(value, message):
    if not value:
        raise ValueError(message)


def numbers(value, size, label):
    require(isinstance(value, list) and len(value) == size, label + ': invalid vector length')
    require(all(type(item) in (int, float) and isfinite(item) for item in value), label + ': nonfinite number')
    return value


def near(actual, expected, tolerance, label):
    actual = numbers(actual, len(expected), label)
    require(all(abs(a - b) <= tolerance for a, b in zip(actual, expected)), label + ': differs from independent expectation')


# a plane is the same plane whichever way SOLIDWORKS orients its normal
def near_axis(actual, expected, tolerance, label):
    actual = numbers(actual, len(expected), label)
    require(any(all(abs(a - sign * b) <= tolerance for a, b in zip(actual, expected)) for sign in (1, -1)), label + ': differs from independent expectation')


def scalar(actual, expected, absolute, relative, label):
    require(type(actual) in (int, float) and isfinite(actual) and isclose(actual, expected, abs_tol=absolute, rel_tol=relative), label + ': differs from independent expectation')


def face_check(entity, point, normal, tolerance):
    require(entity.get('kind') == 'face' and entity.get('surface_kind') == 'plane', 'expected a planar face reference')
    near(entity.get('normal'), normal, 1e-7, 'face normal')
    plane = numbers(entity.get('plane_params_m'), 6, 'native plane parameters')
    scalar(sum((point[i] - plane[i+3] * 1000) * normal[i] for i in range(3)), 0, tolerance, 0, 'face location')


# SOLIDWORKS returns defining references in its own order, so each expected entity must match a distinct native one
def check_references(actual, expected, tolerance):
    require(len(actual) == len(expected), 'defining reference entity roster differs')
    failures = []
    for order in permutations(actual):
        try:
            for entity, wanted in zip(order, expected):
                check_reference(entity, wanted, tolerance)
            return
        except ValueError as exc:
            failures.append(str(exc))
    require(False, failures[0] if failures else 'defining reference entity roster differs')


def check_reference(entity, wanted, tolerance):
    kind = wanted['kind']
    if kind == 'face':
        face_check(entity, wanted['point_mm'], wanted['normal'], tolerance)
    elif kind == 'plane':
        require(entity.get('kind') == 'reference_plane' or entity.get('type') == 'RefPlane', 'expected a native reference plane')
        near_axis(entity.get('normal'), wanted['normal'], 1e-7, 'support plane normal')
        origin = numbers(entity.get('origin_mm'), 3, 'support plane origin')
        scalar(sum((origin[i] - wanted['point_mm'][i])*wanted['normal'][i] for i in range(3)), 0, tolerance, 0, 'support plane incidence')
    elif kind in ('point','vertex','sketch_point'):
        if kind != 'point':
            require(entity.get('kind') == kind, 'native reference entity type differs')
        near(entity.get('point_mm'), wanted['point_mm'], tolerance, 'defining reference point')
    elif kind == 'edge':
        require(entity.get('kind') == 'edge', 'expected native edge reference')
        start = numbers(entity.get('start_mm'), 3, 'edge start')
        end = numbers(entity.get('end_mm'), 3, 'edge end')
        forward = all(abs(a-b) <= tolerance for a,b in zip(start,wanted['start_mm']))
        near(start, wanted['start_mm'] if forward else wanted['end_mm'], tolerance, 'edge start')
        near(end, wanted['end_mm'] if forward else wanted['start_mm'], tolerance, 'edge end')
    elif kind == 'cylinder':
        require(entity.get('kind') == 'face' and entity.get('surface_kind') == 'cylinder', 'expected native cylindrical face')
        values = numbers(entity.get('cylinder_params_m'), 7, 'cylinder parameters')
        near_axis(values[3:6], wanted['axis'], 1e-7, 'cylinder axis')
        near(values[:2], [0,0], tolerance*.001, 'cylinder axis location')
        scalar(values[6]*1000, wanted['radius_mm'], tolerance, 1e-9, 'cylinder radius')
    else:
        raise ValueError('unbound native reference entity expectation')


def check_geometry(reading, expected):
    tolerances = expected['tolerances']
    linear, angular = tolerances['linear_mm'], tolerances['direction']
    require(reading.get('body_count') == expected['body_count'] and type(reading.get('body_count')) is int, 'solid body count differs')
    require(reading.get('surface_body_count') == expected['surface_body_count'], 'unexpected surface bodies')
    scalar(reading.get('volume_mm3'), expected['volume_mm3'], tolerances['volume_absolute_mm3'], tolerances['volume_relative'], 'volume')
    near(reading.get('center_of_mass_mm'), expected['center_of_mass_mm'], linear, 'center of mass')
    near(reading.get('bounds_mm'), expected['bounds_mm'], linear, 'exact body bounds')
    tree = reading.get('feature_tree')
    require(isinstance(tree, list) and len(tree) >= 6, 'feature tree missing')
    require(all(row.get('error_code') == 0 and row.get('warning') is False for row in tree), 'feature diagnostic present')
    targets = [row for row in tree if row.get('name') == 'RecipeFeature']
    require(len(targets) == 1 and targets[0].get('suppressed') is False, 'reference feature missing or suppressed')
    require(any(row.get('name') == 'SeedFeature' for row in tree), 'live seed feature missing')
    require(sum(row.get('type') == 'RefPlane' for row in tree) >= 3, 'built in planes missing')
    require(any(row.get('type') == 'OriginProfileFeature' for row in tree), 'origin feature missing')
    sketches = reading.get('sketches')
    require(isinstance(sketches, list) and any(row.get('name') == 'SeedProfile' for row in sketches), 'seed sketch readback missing')
    bindings = reading.get('parameter_bindings')
    require(isinstance(bindings, list), 'native driving bindings missing')
    for name, value in expected['parameter_bindings'].items():
        matches = [row for row in bindings if row.get('name') == name]
        require(len(matches) == 1 and matches[0].get('driven_state') == 2, 'missing or nondriving binding: ' + name)
        scalar(matches[0].get('system_value'), value, 1e-9, 1e-9, name)
    geometry = expected['geometry']
    reference = reading.get('reference')
    require(isinstance(reference, dict) and reference.get('name') == 'RecipeFeature' and reference.get('type') == targets[0]['type'], 'reference readback missing')
    definition = reference.get('definition', {})
    if 'reference_count' in geometry:
        require(definition.get('selection_count') == geometry['reference_count'], 'native defining reference count differs')
        references = definition.get('references')
        require(isinstance(references, list) and len(references) == geometry['reference_count'], 'native references absent')
        entities = [row.get('entity', row) for row in references]
        require(all(isinstance(row.get('persistent_reference'), str) and row['persistent_reference'] for row in entities), 'native persistent reference identity absent')
    kind = geometry['kind']
    if kind == 'plane':
        origin = numbers(reference.get('origin_mm'), 3, 'plane origin')
        near_axis(reference.get('normal'), geometry['normal'], angular, 'plane normal')
        scalar(sum((origin[i] - geometry['point_mm'][i]) * geometry['normal'][i] for i in range(3)), 0, linear, 0, 'plane incidence')
        check_references(definition['references'], geometry['reference_entities'], linear)
        constraints = definition.get('constraints')
        require(isinstance(constraints, list) and constraints == geometry['constraints'], 'plane constraints differ')
        axes = [numbers(reference.get(key), 3, key) for key in ('x_axis', 'y_axis', 'normal')]
        for axis in axes:
            scalar(sum(x*x for x in axis), 1, angular, 0, 'unit plane basis')
        cross = [axes[0][1]*axes[1][2]-axes[0][2]*axes[1][1], axes[0][2]*axes[1][0]-axes[0][0]*axes[1][2], axes[0][0]*axes[1][1]-axes[0][1]*axes[1][0]]
        near(cross, axes[2], angular, 'right handed plane basis')
    elif kind == 'axis':
        endpoints = numbers(reference.get('axis_endpoints_m'), 6, 'axis endpoints')
        direction = [endpoints[i+3] - endpoints[i] for i in range(3)]
        length = sqrt(sum(x*x for x in direction))
        require(length > 0, 'zero length native axis')
        near([x / length for x in direction], geometry['direction'], angular, 'axis direction')
        point = geometry['point_mm']
        delta = [endpoints[i]*1000 - point[i] for i in range(3)]
        projection = sum(delta[i]*geometry['direction'][i] for i in range(3))
        near([delta[i]-projection*geometry['direction'][i] for i in range(3)], [0,0,0], linear, 'axis line location')
        expected_points = [point, [point[0], point[1], expected['bounds_mm'][5]]]
        for entity, wanted in zip(definition['references'], expected_points):
            require(entity.get('kind') == 'vertex', 'axis reference is not a vertex')
            near(entity.get('point_mm'), wanted, linear, 'axis vertex')
    elif kind == 'point':
        near(reference.get('point_mm'), geometry['point_mm'], linear, 'reference point')
        if 'point_type' in geometry:
            require(definition.get('type') == geometry['point_type'], 'reference point type differs')
            face_check(definition['references'][0], geometry['point_mm'], [0,0,1], linear)
    elif kind == 'coordinate_system':
        for key in ('origin_mm', 'x_axis', 'y_axis', 'normal'):
            near(reference.get(key), geometry[key], linear if key == 'origin_mm' else angular, 'coordinate system ' + key)
        origin = definition.get('origin_reference', {})
        require(origin.get('kind') == 'vertex' and origin.get('persistent_reference'), 'coordinate origin identity missing')
        near(origin.get('point_mm'), geometry['origin_mm'], linear, 'coordinate origin reference')
        require(len(definition.get('x_references', [])) == 1 and len(definition.get('z_references', [])) == 1, 'coordinate axis references missing')
        require(not definition.get('y_references', []) and definition.get('y_flipped') is False, 'coordinate inferred y axis differs')
        for axis, key in (('x', 'x_axis'), ('z', 'normal')):
            entities = definition[axis + '_references']
            check_references(entities, [geometry['axis_references'][axis]], linear)
            require(entities[0].get('persistent_reference'), 'coordinate axis persistent identity missing')
            start = numbers(entities[0].get('start_mm'), 3, 'coordinate edge start')
            end = numbers(entities[0].get('end_mm'), 3, 'coordinate edge end')
            direction = [end[i] - start[i] for i in range(3)]
            length = sqrt(sum(value * value for value in direction))
            require(length > linear, 'coordinate edge has zero length')
            alignment = sum(direction[i] * geometry[key][i] for i in range(3)) / length
            scalar(abs(alignment), 1, angular, 0, 'coordinate selected edge alignment')
            require(definition.get(axis + '_flipped') is (alignment < 0), 'coordinate axis flip differs from selected direction')
    elif kind == 'bounding_box':
        for key in ('fit', 'include_hidden', 'include_surfaces'):
            require(definition.get(key) == geometry[key], 'bounding box option differs: ' + key)
        points = reference.get('box_points_mm')
        require(isinstance(points, list) and len(points) >= 8, 'bounding box native points missing')
        for point in points:
            numbers(point, 3, 'bounding box point')
        bounds = [min(p[i] for p in points) for i in range(3)] + [max(p[i] for p in points) for i in range(3)]
        near(bounds, geometry['bounds_mm'], linear, 'bounding box sketch bounds')
        require(len(reference.get('box_segments', [])) == 12, 'bounding box does not retain twelve native edges')
    elif kind == 'mate_reference':
        mate = definition['references'][0]
        require(mate.get('mate_type') == geometry['mate_type'] and mate.get('alignment') == geometry['alignment'], 'mate reference options differ')
        face_check(mate['entity'], geometry['face_point_mm'], geometry['face_normal'], linear)
    else:
        raise ValueError('unbound reference geometry verifier')


def VerifyReference(output, frozen):
    output = Path(output).resolve()
    require(isinstance(frozen, dict) and frozen.get('schema_version') == 1, 'invalid sealed reference expectation')
    manifest_path = output / 'ReferenceManifest.json'
    manifest = CheckManifest(loads(manifest_path.read_text()))
    manifest_pin = sha256(manifest_path.read_bytes()).hexdigest()
    require(manifest_pin == frozen.get('manifest_sha256'), 'reference manifest changed after expectation freeze')
    require(frozen.get('expectations') == {case['id']: {'baseline': ReferenceExpect(case), 'edited': ReferenceExpect(case, True)} for case in manifest['cases']}, 'sealed expectations differ from independent verifier')
    source_receipt_path = output / 'SourceReceipt.json'
    source_receipt = loads(source_receipt_path.read_text())
    require(source_receipt == {key:value for key,value in frozen.items() if key != 'expectations'}, 'native source receipt differs from sealed expectations')
    source_receipt_pin = sha256(source_receipt_path.read_bytes()).hexdigest()
    processes = []
    controls = []
    for phase in ('first','second','third'):
        require(not (output / (phase + '-failure.json')).exists(), 'native reference phase recorded failure: ' + phase)
        owner = loads((output / (phase + '-owner.json')).read_text())
        native = loads((output / (phase + '-native.json')).read_text())
        control = loads((output / (phase + '-controls.json')).read_text())
        require(type(owner.get('pid')) is int and owner['pid'] > 0 and owner.get('owned_process_exit_observed') is True and owner.get('forced_owned_cleanup') is False, 'native owned process did not exit normally')
        require(native.get('pid') == owner['pid'] == control.get('pid') and native.get('initial_documents') == 0 and native.get('background_control') is True and native.get('normal_exit_requested') is True and native.get('cleanup_errors') == [] and 'failure' not in native, 'native lifetime receipt invalid')
        require(owner.get('source_revision') == frozen.get('source_revision') and owner.get('manifest_sha256') == manifest_pin and owner.get('source_receipt_sha256') == source_receipt_pin, 'native owner source identity differs from sealed request')
        require(owner.get('unrelated_processes_unchanged') is True and isinstance(owner.get('unrelated_processes_before'), list) and owner['unrelated_processes_before'] == owner.get('unrelated_processes_after'), 'unrelated native processes changed')
        processes.append(owner['pid'])
        require(control.get('application_build'), 'native application build missing')
        for label in ('before','after'):
            reading = control.get(label, {})
            require(type(reading.get('body_count')) is int and reading['body_count'] > 0 and type(reading.get('volume_mm3')) in (int,float) and isfinite(reading['volume_mm3']) and reading['volume_mm3'] > 0, 'unhealthy control')
            numbers(reading.get('center_of_mass_mm'), 3, 'control center of mass')
            controls.append(reading)
    require(len(set(processes)) == 3, 'reference phases reused a process')
    for reading in controls[1:]:
        require(reading['body_count'] == controls[0]['body_count'], 'healthy control body count drift')
        scalar(reading['volume_mm3'], controls[0]['volume_mm3'], 1e-5, 1e-8, 'healthy control volume')
        near(reading['center_of_mass_mm'], controls[0]['center_of_mass_mm'], 1e-5, 'healthy control center')
    reports = []
    for case in manifest['cases']:
        directory = output / case['id']
        require(directory.is_dir() and not directory.is_symlink(), 'case artifact directory invalid')
        report_path = directory / 'measurements.json'
        report = loads(report_path.read_text())
        receipt = loads((directory / 'receipt.json').read_text())
        require(receipt.get('measurement_receipt_sha256') == sha256(report_path.read_bytes()).hexdigest() and receipt.get('errors') == 0, 'measurement receipt hash invalid')
        require(report.get('case') == case and report.get('manifest_sha256') == manifest_pin, 'native report does not match frozen case')
        require([report.get(key) for key in ('authoring_process_id','reopen_process_id','archive_reopen_process_id')] == processes, 'native case processes differ from lifetime receipts')
        saves = report.get('saves')
        require(isinstance(saves, list) and len(saves) == 7 and len({row.get('file') for row in saves}) == 7, 'incomplete reference artifact roster')
        require(receipt.get('native_files') == saves, 'native artifact receipt differs')
        require({row['file'] for row in saves} == {'A.SLDPRT','E.SLDPRT','B.SLDPRT','A.step','A.x_t','E.step','E.x_t'}, 'reference artifact roster differs')
        for saved in saves:
            path = directory / saved['file']
            require(path.is_file() and not path.is_symlink() and path.stat().st_size == saved.get('size_bytes') and sha256(path.read_bytes()).hexdigest() == saved.get('sha256'), 'reference artifact hash or size differs')
            require(saved.get('save_errors') == 0 and saved.get('save_warnings') == 0, 'native save reported diagnostics')
        expectations = frozen['expectations'][case['id']]
        observed = report.get('observations', {})
        for label in ('baseline','unchanged_rebuild','restored','unsuppressed'):
            check_geometry(observed.get(label, {}), expectations['baseline'])
        fresh = observed.get('fresh_reopen', {})
        require(fresh.get('open_status') == {'errors':0,'warnings':0}, 'native fresh reopen diagnostics')
        check_geometry(fresh.get('measurements', {}), expectations['baseline'])
        check_geometry(observed.get('edited', {}), expectations['edited'])
        suppressed = observed.get('suppressed', {})
        target = [row for row in suppressed.get('feature_tree', []) if row.get('name') == 'RecipeFeature']
        require(len(target) == 1 and target[0].get('suppressed') is True, 'native suppression evidence absent')
        require(suppressed.get('body_count') == 1, 'reference suppression changed solid body count')
        edit = observed.get('native_edit', {})
        require(edit.get('parameter') == case['edit']['parameter'] and edit.get('initial_system_value') == edit.get('restored_system_value') and edit.get('initial_system_value') != edit.get('edited_system_value'), 'driving edit restoration evidence invalid')
        reopened = observed.get('reopened_files')
        require(isinstance(reopened, dict) and set(reopened) == {'A.SLDPRT','E.SLDPRT','B.SLDPRT'}, 'archive reopen roster incomplete')
        for filename, reading in reopened.items():
            require(reading.get('open_status') == {'errors':0,'warnings':0} and reading.get('process_id') == processes[2], 'native archive open failed or reused writer')
            check_geometry(reading, expectations['edited' if filename == 'E.SLDPRT' else 'baseline'])
        reports.append({'id':case['id'],'scope_id':expectations['baseline']['scope_id'],'split':case['split'],'native_capture_verified':True,'decode_qualified':False,'writer_qualified':False,'measurements_sha256':sha256(report_path.read_bytes()).hexdigest()})
    return {'schema_version':1,'manifest_sha256':manifest_pin,'cases':reports,'native_capture_verified':True,'decode_qualified':False,'writer_qualified':False}
