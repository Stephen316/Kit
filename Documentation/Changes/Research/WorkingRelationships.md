# Typed relationship candidates in working part reads

Use RunSolidWorks.py with an existing pinned working-file profile and a
local part. Start a fresh run for a changed runner. Resume only with the
original configuration. In Results.txt look for proposed changes. Inspect
the corresponding `relationships` entry in the document receipt for
before and candidate IDs, the typed trace, source and rule hashes, and
any hold. IDs are local to the same part.

Only strict reads with a stream-order sketch support are considered.
The ordinary active Config-0 walk checks [support objects](TypedSupports.md)
and the [curve prefix](CurveSource.md). Each proposal must agree with the
strict identities, owner types, names and timeline spans. The curve
proposal retains the existing input order and adds the referenced sketch.
A [conflicting sketch](../../Gotchas/Research/SketchParentIdentity.md)
holds the curve proposal while preserving established support comparisons.

The read uses no recipe name, native measurement or model call. It does
not infer a curve subtype, target face or extra plane edge. A hold in
this diagnostic does not reject the strict document. Results never
rewrite the neutral model or grant independent validation, portable
completion or native acceptance.

## Verification

The working runner at 955ed5b495 used reader 2db4199026dc3 on 18
exposed projection saves. Against b59b05ce90 every strict document
retained its SHA-256 and previous receipt fields. All 18 checkpoints
were reused on resume with identical relationship results. Comparison
with reopened measurements confirmed 22 unchanged supports, four plane
corrections and 18 missing sketch inputs.

Five additional training saves produced no curve proposals. Four retained
their measured support and one had no fallback comparison. In two process
replays with an intentionally conflicting input sketch, the curve was held
and the two support comparisons survived. These are offline research checks.
