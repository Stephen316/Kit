# SPDX-License-Identifier: MIT
from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.Reference.ReferenceVerify import check_geometry, require, scalar


def CheckReference(CaseValue, Observed):
    expected = ExpectedRecipe(CaseValue)
    check_geometry(Observed, expected)
    require(Observed.get('units_code') == (3 if CaseValue['options']['variant'] == 'units-inch' else 5), 'reference display units differ')
    reference = Observed['reference']
    if expected['geometry']['kind'] in ('plane', 'axis'):
        require(reference['type'] == ('RefPlane' if expected['geometry']['kind'] == 'plane' else 'RefAxis'), 'reference native feature type differs')
    for name, value in CaseValue['parameters'].items():
        matches = [row for row in Observed['parameter_bindings'] if row['name'] == name]
        require(len(matches) == 1 and matches[0]['full_name'].split('@')[1:2] == ['RecipeFeature'], 'reference driver belongs to another feature')
        scalar(matches[0]['system_value'], value * (3.141592653589793 / 180 if name == 'angle_deg' else .001), 1e-10, 1e-9, 'reference driver')
