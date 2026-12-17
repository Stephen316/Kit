# SPDX-License-Identifier: MIT
from CaptureTools.Catalogue.SolidWorks.Reference.ReferenceCases import CheckReference


def ReferenceCase(CaseValue):
    recipe = CaseValue['recipe']
    params = {'seed_radius_mm': 10, 'seed_height_mm': 10} if recipe in ('plane-tangent', 'plane-projected') else {'seed_width_mm': 40, 'seed_depth_mm': 20, 'seed_height_mm': 10}
    params.update(CaseValue['parameters'])
    name = 'seed_radius_mm' if recipe in ('plane-tangent', 'plane-projected') else 'seed_height_mm'
    return CheckReference({'id': 'catalogue', 'recipe': recipe, 'parameters': params, 'edit': {'parameter': name, 'value': 11}, 'split': 'discovery'})


def ReferenceProgram(CaseValue, Descriptor):
    case = ReferenceCase(CaseValue)
    seed = {name: value for name, value in case['parameters'].items() if name.startswith('seed_')}
    return {'schema': 1, 'recipe_sha256': Descriptor['written_recipe_sha256'], 'seed': seed,
        'profile': {'kind': 'reference_geometry', 'support': 'plane', 'origin_mm': [0, 0, 0], 'recipe': case['recipe'], 'parameters': CaseValue['parameters']},
        'operation': {'kind': 'reference', 'effect': 'keeps', 'feature_name': 'RecipeFeature'},
        'bindings': {name: {'owner': owner, 'field': field} for name, (owner, field) in Descriptor['native_fields'].items()}}
