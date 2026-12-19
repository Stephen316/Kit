# SOLIDWORKS capture definition writeback

Capture builders use a shared transaction to acquire feature selections, apply
edits, check `ModifyDefinition`, rebuild, and compare the requested values with a
fresh definition. The transaction releases rollback selection access on a failed
edit. The dimension path searches the feature's display dimensions and named
parameters and uses the active configuration option for `SetSystemValue3`.

Sheet creation passes the requested thickness, bend radius, and allowance to the
base flange creation API. Subsequent thickness edits use a resolved driver or the
base flange's documented thickness override when SOLIDWORKS exposes no matching
driver. The harness verifies the flange, sheet-metal feature, and body thickness.
Delete Face writeback binds the existing face list with the requested delete mode.

The sketch finalizer constrains under-defined 3D entities with native fixed
relations. It checks solver status and preserves authored dimensions. Planar
sketches retain their existing origin-based dimensioning.

`CompileCheck.ps1` printed `compiled`. Offline preflight against the extracted
vendor help reported zero errors and zero definition writeback warnings. The
starting revision reported 76 writeback warnings, all on selection transport
or new definitions submitted to `CreateFeature`. The planar finalizer selection
and dimensioning calls were compared with the starting revision.

Live capture and fresh reopen remain pending. Verify the Delete Face fill mode
and closed solid, the edited sheet thickness and bend parameters, and the fully
defined 3D loft centerline with unchanged coordinates. Run the existing planar,
face deletion, and base flange controls alongside the repaired recipes.

[Capture harness](../../../Reference/Research/SolidWorksCaptureAuthoring.md)
