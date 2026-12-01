# Push ref limit

A stack push can contain multiple branch updates, but this repository rejects pushes that update more than five branches or tags.

On 2026-11-30, the twelve-branch integration push failed with `GH013` and `Pushes can not update more than 5 branches or tags`. The atomic push changed no remote refs. Three subsequent atomic pushes with four branches each succeeded.

Publish at most five refs per push. Verify each accepted head before requesting its review. Preserve normal fast-forward checks and repository protections.
