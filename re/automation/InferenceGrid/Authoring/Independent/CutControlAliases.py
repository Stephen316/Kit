# SPDX-License-Identifier: MIT
"""Include conditional cut aliases when comparing capture programs."""
from CaseEvidence import CaseToken, ControlTokens
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from Records import digest


def Tokens(case):
    tokens = set(ControlTokens(case))
    if case['recipe'] != 'P04':
        return tokens
    normalized = ValidateSolid({k:v for k,v in case.items() if k != 'id'})
    params, options = normalized['parameters'], normalized['options']
    states = [(params, options),
              (params, dict(options, basis='YZ', direction=1, termination='blind')),
              (params, dict(options, termination='through_all'))]
    for key,value in params.items():
        if key == 'cut_depth_mm' and options['termination'] == 'through_all':
            continue
        changed = (value + params[key[4:]]) / 2 if key.startswith('cut_') else value * 1.1
        states.append((dict(params, **{key:changed}), options))
    for values,state in states:
        tokens.add(CaseToken(dict(recipe='P04', parameters=values, options=state)))
        if state['termination'] == 'through_all':
            shape = {k:float(v) for k,v in values.items() if k != 'cut_depth_mm'}
            tokens.add('p04-through-all:'+digest(dict(parameters=shape,options=state)))
    return tokens
