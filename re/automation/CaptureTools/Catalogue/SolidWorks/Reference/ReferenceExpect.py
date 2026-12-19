from copy import deepcopy
from math import cos, pi, sin

from CaptureTools.Catalogue.SolidWorks.Reference.ReferenceCases import CheckReference, RECIPES


def ReferenceExpect(case, edited=False):
    case = CheckReference(case)
    params = deepcopy(case['parameters'])
    if edited:
        params[case['edit']['parameter']] = case['edit']['value']
    recipe = case['recipe']
    height = params['seed_height_mm']
    cylinder = recipe in ('plane-tangent', 'plane-projected')
    if cylinder:
        radius = params['seed_radius_mm']
        volume = pi * radius ** 2 * height
        center = [0, 0, height / 2]
        bounds = [-radius, -radius, 0, radius, radius, height]
    else:
        width, depth = params['seed_width_mm'], params['seed_depth_mm']
        volume = width * depth * height
        center = [width / 2, depth / 2, height / 2]
        bounds = [0, 0, 0, width, depth, height]
    geometry = {}
    if recipe == 'ref-axis':
        geometry = {'kind': 'axis', 'point_mm': [width, 0, 0], 'direction': [0, 0, 1], 'reference_count': 2}
    elif recipe == 'ref-point':
        geometry = {'kind': 'point', 'point_mm': [width / 2, depth / 2, height], 'reference_count': 1, 'point_type': 4}
    elif recipe == 'ref-com':
        geometry = {'kind': 'point', 'point_mm': center}
    elif recipe == 'ref-csys':
        geometry = {'kind': 'coordinate_system', 'origin_mm': [width, 0, 0], 'x_axis': [0, 1, 0], 'y_axis': [-1, 0, 0], 'normal': [0, 0, 1]}
        geometry['axis_references'] = {
            'x': {'kind': 'edge', 'start_mm': [width, 0, 0], 'end_mm': [width, depth, 0]},
            'z': {'kind': 'edge', 'start_mm': [width, 0, 0], 'end_mm': [width, 0, height]},
        }
    elif recipe == 'ref-bounding-box':
        geometry = {'kind': 'bounding_box', 'bounds_mm': bounds, 'fit': 1, 'include_hidden': False, 'include_surfaces': False}
    elif recipe == 'ref-mate-reference':
        geometry = {'kind': 'mate_reference', 'reference_count': 1, 'mate_type': 2, 'alignment': 0,
            'face_normal': [0, 0, 1], 'face_point_mm': [width / 2, depth / 2, height]}
    else:
        point = [0, 0, height]
        normal = [0, 0, 1]
        constraints = {'ref-plane-three-points': [4, 4, 4], 'plane-coincident': [4], 'plane-offset': [8],
            'plane-mid': [128, 128], 'plane-angle': [16 | 256, 4], 'plane-parallel': [1, 4],
            'plane-perpendicular': [2, 4], 'plane-tangent': [32 | 256, 1], 'plane-projected': [64 | 1024, 32], 'plane-view': [4096]}[recipe]
        if recipe == 'plane-offset':
            point = [0, 0, params['offset_mm']]
            if params['offset_mm'] < 0:
                constraints = [8 | 256]
        elif recipe == 'plane-mid':
            point = [0, 0, height / 2]
        elif recipe == 'plane-perpendicular':
            point, normal = [width / 2, 0, 0], [1, 0, 0]
        elif recipe == 'plane-angle':
            angle = params['angle_deg'] * pi / 180
            normal = [0, sin(angle), cos(angle)]
        elif cylinder:
            point, normal = [radius, 0, height / 2], [1, 0, 0]
        geometry = {'kind': 'plane', 'point_mm': point, 'normal': normal, 'reference_count': len(constraints), 'constraints': constraints}
        front = {'kind': 'plane', 'point_mm': [0,0,0], 'normal': [0,0,1]}
        top = {'kind': 'face', 'point_mm': [0,0,height], 'normal': [0,0,1]}
        if recipe == 'ref-plane-three-points':
            references = [{'kind':'vertex','point_mm':p} for p in ([0,0,height],[width,0,height],[0,depth,height])]
        elif recipe == 'plane-coincident':
            references = [top]
        elif recipe == 'plane-offset':
            references = [front]
        elif recipe == 'plane-mid':
            references = [top, {'kind':'face','point_mm':[0,0,0],'normal':[0,0,-1]}]
        elif recipe == 'plane-angle':
            references = [top, {'kind':'edge','start_mm':[0,0,height],'end_mm':[width,0,height]}]
        elif recipe == 'plane-parallel':
            references = [front, {'kind':'vertex','point_mm':[width,depth,height]}]
        elif recipe == 'plane-perpendicular':
            references = [{'kind':'edge','start_mm':[0,0,0],'end_mm':[width,0,0]}, {'kind':'point','point_mm':[width/2,0,0]}]
        elif recipe in ('plane-tangent','plane-projected'):
            side = {'kind':'cylinder','radius_mm':radius,'axis':[0,0,1]}
            if recipe == 'plane-tangent':
                references = [side, {'kind':'plane','point_mm':[0,0,0],'normal':[1,0,0]}]
            else:
                references = [{'kind':'sketch_point','point_mm':[case['parameters']['seed_radius_mm']*3,0,case['parameters']['seed_height_mm']/2]}, side]
        else:
            references = [{'kind':'vertex','point_mm':[width,depth,height]}]
        geometry['reference_entities'] = references
    bindings = {}
    for key, value in params.items():
        native_name = 'seed_diameter_mm' if key == 'seed_radius_mm' else key
        bindings[native_name] = value * (pi / 180 if key == 'angle_deg' else .002 if key == 'seed_radius_mm' else .001)
        if key == 'offset_mm':
            bindings[native_name] = abs(bindings[native_name])
    return {'scope_id': RECIPES[recipe], 'recipe': recipe, 'body_count': 1, 'surface_body_count': 0,
        'volume_mm3': volume, 'center_of_mass_mm': center, 'bounds_mm': bounds,
        'geometry': geometry, 'parameter_bindings': bindings,
        'tolerances': {'linear_mm': 1e-5, 'direction': 1e-7, 'volume_relative': 1e-8, 'volume_absolute_mm3': 1e-5},
        'qualification': {'capture': 'unverified', 'decode': 'unverified', 'write': 'unclaimed', 'native': 'unverified'}}
