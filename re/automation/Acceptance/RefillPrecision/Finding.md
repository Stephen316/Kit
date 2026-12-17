# Independent refill numeric boundary

## Scope and ownership

This is the precision and follow-up restriction implementation for `SW-AUTO-PIPELINE`.
Codex owns branch `codex/refill-precision-slots`, stacked on PR #656 at `dcc078a6fe2dd734762d3354d32d145d05c58d93`.
The parent task owns project cards, the shared register, native execution and qualification.
Dependencies are the frozen independent gate, recipe compiler, exposure store and existing authoring selector.
The exit is exact offline numeric-boundary verification and deterministic scoped selection against the real frozen controller.
Native acceptance remains `not_established`; no native calls were made.

## Confirmed boundary

The retained move-body case compiled `dx_mm` edit `10.754728078500001`.
The observation wrote `10.7547280785`.
The corresponding `CheckProgramReads` exact equality check correctly rejected it.

External evidence under `D:/Cg27A/QualificationNative02/qualification/NativeAttempts` was read only:

- `18f1e24b3efa744c-f68fcd94/Capture/Case9acdeb74608bb2ae/ConfiguredCase.json`, SHA-256 `9acdeb74608bb2ae41c54bfa8833078bab02096325df2d90dcf03159b30ba72a`
- `18f1e24b3efa744c-f68fcd94/Capture/second-gori95go/Native.json`, SHA-256 `e323721d9c4aa74d27dd01d216c88f01e0e0f5f2919e07ab36b83224d6e1e60b`
- The second attempt repeats the same configured-case hash under `18f1e29217d28480-28e63eb4/Capture/Case9acdeb74608bb2ae/ConfiguredCase.json`

The harness parses JSON through `JavaScriptSerializer` and converts numeric fields through `NumberValue` in `CaptureTools/Catalogue/SolidWorks/Programs/ProgramData.cs`.
`ProgramSecond` in `ProgramPhases.cs` emits that converted value as the edit observation.
The isolated Windows PowerShell process reproduced the failure with no CAD dependencies.
The JSON token becomes `System.Decimal`, and `Convert.ToDouble` changes the binary64 value before serialization.
This is a confirmed research transport boundary, not a CAD format rule.
The [framework implementation](https://github.com/microsoft/referencesource/blob/main/System.Web.Extensions/Script/Serialization/JavaScriptSerializer.cs) uses roundtrip formatting for doubles.
The serializer output therefore preserves the already-changed double.

Refuted: rounding only baseline parameters to eight decimal places makes all generated edits exact.
The recipe compiler adds five percent to create independent edits, which can restore additional binary64 digits.

## Selection rule

For each of the existing sixteen deterministic attempts, snap the salted proposal to a binary lattice with a step of `5 * 2**(frexp(original).exponent - 12)`.
This keeps a finite, deterministic pool and makes the ordinary five-percent increment a binary fraction.
The compiler still validates domains and coupled controls.

After compilation, require every baseline parameter and edit value to have an exact decimal representation.
Require that decimal's integer coefficient and power-of-ten divisor to be at most `2**53`.
Both conversion intermediates then fit exactly in binary64, and their exact quotient is the original representable binary fraction.
Reject other candidates rather than changing a challenge or its numeric verifier.
This is deliberately conservative; special domain-bound edits can reduce the available pool.

## Executed process evidence

Python 3.14 ran the real `RunRefill.py` through `CheckRefill.py` against the frozen baseline `45bb1e41f156d262972dc761d37b8bd7bea0671f01c5b7372670aadec123fc93`.
Inputs were the existing `RuntimeGuard/CompletionSupervisor.json` and frozen exposure store used by `QualificationConfig02.json`.
Every run reserved `D:/Cg27A/QualificationNative02/Selection/Selection.json`, SHA-256 `6d8958f5f54206c723d2c8da1748ba74cb1e063eee01d28f214f74411a6ce608`.

- [Scoped verification](ScopedVerification.json): `--slot move-body --slot revolve-two-direction`, seven four-case rounds, one two-case round, then zero cases with exit `3`
- [All-rule verification](AllVerification.json): seven eight-case rounds, one two-case round, then zero cases with exit `3`; all eight earlier recipe guards remain held
- Restricted selection emits no follow-up assignment for hole or scale rules
- Repeated fresh-process output is identical; prior selections and frozen exposures never overlap
- Unknown baselines, unknown slots, existing outputs and refused independent rules are rejected
- Supervisor, owner status and exposure store hashes remain unchanged
- Explicit `--slot switch/extrude-thin` produced zero assignments and retained the recipe guard

The scoped run checked 188 control values and the all-rule run checked 244.
Every selected value survived `JavaScriptSerializer` parsing, `Convert.ToDouble` and serialization exactly.
Each numeric-boundary process also had to reproduce the known failing value's change.
The first scoped process's [inputs](Controls.json) and [native numeric output](NativeControls.json) are retained.
[Input pins](InputPins.json) bind the reserved selection and numeric verifier.
The verification summaries pin each selector source file.

The verifier writes failure-injection records only to its own copied SQLite store.
No live ledger, supervisor, allowance, shared register, native file or `QualifiedRead.py` was changed.
These are authoring proposals and transport checks, not qualified rules or successful CAD conversion.
