# Separate source coverage from readiness

A review can assess every supplied change while CI or post-merge publication remains pending.
Review 6103113573 on PR #413 reported no findings but marked coverage incomplete because the audit and image rebuild were pending.
Those readiness stages must remain explicit, but their pending state alone does not prove missing source coverage.

The prompt now requires a particular missing source, changed contract or unsupported completion claim when it reports incomplete coverage.
The trusted publisher independently checks readiness before approval.
A complete review must still reject actual defects, missing necessary evidence and unsupported claims.
See [the confidence rubric](../../../Changes/Review/PragmaticReview.md).
