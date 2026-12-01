# Closed-profile member ownership in semantic comparison

The research comparator checks that each declared closed-profile member identity belongs to a typed entity in the declaring sketch.
An invalid member adds `profile_member_outside_sketch` to the source issues.
The issue records the operand path and a digest of the declared identity.
The graph retains the original ordered links for correspondence and difference reporting.
Bulk comparison and the research worker use the same graph projection.

Read `sources.left.unresolved` and `sources.right.unresolved` in the [comparison report](../../../../Reference/Research/SemanticComparison.md).
Use the recorded member path to find the original operand in the sealed input.
An otherwise equal pair with this issue returns `unresolved` and exit `3`.
Geometry closure and native acceptance require their own evidence.

## Verification

The process regression writes two independently sealed inputs through the interchange codec and runs `SemanticComparison.py`.
For each malformed pair, both input copies contain one profile operand bound to either a parameter or an entity from another sketch.
At base `304b8b6ec5914c0cfcc3aca4fcc0c88d905e6887`, both cases returned `equal_observed_graph` and exit `0`.
With the ownership check, both cases return `unresolved` and exit `3`, with the expected operand path and target digest.
The renamed, reordered rectangle and Boss control still returns `equal_observed_graph` and exit `0`.
The subprocess checks verify input bytes and qualification markers after execution.
On Windows with Python 3.14.6 and pytest 9.1.1, all 82 direct comparison process cases passed across the comparison, numeric, value-domain and wire-alias modules.

The three local reports from Python 3.14.6 have these SHA-256 values.

| Input pair | Report SHA-256 |
| --- | --- |
| Parameter target | `1e01b7737eeafae1c00e58dee28e9c3a9a5e3d8ac3561b1e908a947eda1eaf8d` |
| Foreign sketch entity | `a817ddcbc44a7795e3b763435bee373baf28a91ed4638e5e31d52ef7e78e5101` |
| Valid reidentified Boss | `9e323ea6523d016887a7765b844ab0418d347cbdad8cb3cb2c500d2b94146808` |

The [closed-profile ownership gotcha](../../../../Gotchas/Research/Comparison/ClosedProfileMemberOwnership.md) records the source diagnosis procedure.

Integration with accepted main `25270455c` preserves both profile-member
ownership and the Boss direction-owner observation. The conflict resolution
retains both sets of imports and documentation. All 14 real semantic session
process cases passed in 6.20 seconds on the merged working tree; planning
generation and freshness passed. Current-head CI and queue acceptance remain
pending. This evidence establishes neither native acceptance nor qualification.

Queue candidate `20ed18f441982793161b99fabdb946cd46824b74` exposed two
stale support-refusal assertions after principal-plane proof was integrated.
The compatibility cases now expect unavailable part text at public entry points
and retained native-only history at direct entry points for the two original
archive controls. Other controls retain their exact support refusal. Every
no-output, stream and destination-preservation assertion remains intact.
All 12 native-file refusal integration cases passed in 8.21 seconds; steering
and Black pass. See the [refusal-order gotcha](../../../../Gotchas/Conversion/Solidworks/Fixtures/SupportRefusalOrder.md).
Fresh CI and queue acceptance remain pending.
