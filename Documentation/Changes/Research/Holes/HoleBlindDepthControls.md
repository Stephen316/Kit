# Blind hole depth controls

The qualification-only `hole-depth-qualification` recipe accepts an explicit blind depth from 2 to 8 mm in a 10 mm seed. Its catalogue authoring path supplies that depth to the native hole creation call, checks the reopened depth, and computes expected material removal from the written depth. Existing simple-hole and support qualification defaults remain 5 mm. The new recipe has no automatic capture authority.

`HoleDepthChallenge.Prepare(exposed, claimed, source_revision, baseline, snapshot, build)` creates four role-disjoint cases at 2.5, 4, 6 and 7.5 mm, with independent baseline and diameter-edit volume and center-of-mass expectations. It excludes supplied exposure and claim tokens. `Replay(plan, sha256)` rechecks the exact case, role, source, token and expectation pins without native access. A separate owner and capture-request integration is still required before any capture; this plan does not authorize or perform one.

Offline smoke checks compiled and round-tripped all four cases, compared independent expectations with the catalogue expectation path for baseline and edit, checked exposure exclusion and tamper rejection, and confirmed the old 5 mm default. The catalogue compiled against installed interop assemblies. No native capture or measured transfer was performed.
