# Distinguish resolved SOLIDWORKS diameter operands

The research reader evidence retains the saved `native:8136:0` token.
It suppresses the generic uninterpreted-code finding when the token is
already bound to the exact typed circle diameter. The sketch, operation
step and parameter must have the same owner. The measured scalar and its
provenance must agree with the constraint, and the archive operand index
must select the unique circle with the matching diameter. The native
reference stays visible in the decoded export.

Run04 native checkpoint
`1771644d1bad61ab5113029c8b18c766bfee884fb4d48186539e1ad31b244a2f`
records a driving diameter of 17.48 mm on the `RecipeProfile` feature and
the single circle with native segment ID `[0, 1]` and radius 8.74 mm.
The SDK reports the same owner, size and circle binding.

## Verification

The receipt-bound replay ran 11 Run04 cases with 77 archives using
reader `483fcc91d0a8f6c838a12b938ccd2448721459a6`. The neutral archive
hashes matched the original replay on all 77 files. The evidence report
cleared 16 occurrences of the redundant operand warning and kept the
other unresolved findings. Wrong target and point references preserved
the warning when substituted in an actual decoded archive.

The circle construction classification remains open. The native reopen
reports an authored circle while the SDK marks it as construction.
This comparison makes no claim about full feature or native acceptance.
