# Switch challenges need executable request options

The typed fillet builder already supported tangent propagation off.
ProgressCapture accepted only recipe parameters, so that variant could not reach the native owner through a challenge request.
The same boundary prevented selecting extrusion direction while varying the signed start offset independently.

Use `options.variant` with `baseline` or `tangent-chain-off` for `fillet-constant`.
Use signed `offset_mm` and integer `options.direction` independently for `extrude-offset-start`.
Keep all other dimensions fixed when testing one switch.
Boolean numeric parameters and caller-supplied compiled programs remain invalid.

Offline preparation checks the request and actual compiler only.
It does not establish a native observation or bypass the source, scope and owner guards.
See [switch challenge authoring](../../../../Changes/Research/Supervisor/Catalogue/Scheduling/SwitchChallengeAuthoring.md).
