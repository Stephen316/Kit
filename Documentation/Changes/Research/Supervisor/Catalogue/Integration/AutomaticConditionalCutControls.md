# Automatically prepare conditional P04 controls

Run the [offline disjoint challenge planner](DisjointChallenges.md) with
the current trusted validation report. When the held P04 rule requires
a blind depth, the planner checks for the through-all owner transition.
It replays the pinned conditional evidence when the rule identity,
field roster, reader revision, and capture snapshot agree.

Inspect `conditional_proposals.P04.cases` for the two candidate plans.
The planner checks normalized case tokens for the base, edits, and
variants. It excludes inputs from the exposure ledger, cohort plans,
and existing claims. Through-all controls also share a token when their
only difference is the unused blind-depth input.

The scalar rule remains held. The proposals use the existing discovery
capture mode. The planner still exits 3 and grants no capture authorizations.
The `--conditional-cut` flag remains available when the caller requires a
conditional result instead of retaining a diagnostic hold.

## Validate the owner request

`BuildP04Request` converts a compiled proposal to the request format used
by the capture owner. `ValidateP04Request` requires all six driving
dimensions and an XY forward blind baseline. The pinned capture builder
supplies the through-all variant. The validator performs no ownership
changes. The caller must enforce the existing capture guard.

## Retained process evidence

At revision `1b8397fdeb1ec3ce58b36503d9b3ae03089f4517`,
the default command checked the live validation baseline starting
`7467f4220b5f`. It rechecked 650 blind and 65 through-all saves with
zero refusals. The planner selected `solidworks:4442911591764b6d`
and `solidworks:ac511b9d83c73b00`, each with ten distinct case tokens.
The report SHA-256 was
`79ef13aff3baf3a9cc24152f2c502e5e3a4392c5b26f7719cd500ac436b06329`.
Run37 still held native capture for the feature.

Both requests matched the configuration files written by the pinned
`PrepareBatch` process at `3d6f8f40a9668cae963b901f21a0d6f6f3556509`.
An isolated process refused six unsupported option sets and one altered
proposal. The separate top-level `--prepare-only` attempt timed out.
No native calls or ledger writes occurred.

See the [through-all depth alias](../../../../../Gotchas/Research/Supervisor/CaptureGuard/Authoring/ThroughCutThroughAllDepthAlias.md).

See [working cut routing](../../../Workers/SolidWorks/Extrusions/WorkingConditionalCutRoute.md) for the batch entry point.
