# Typed support replay for SOLIDWORKS sketches

Run the [parent contrast command](ParentContrasts.md) on exposed projection
training manifests with a clean pinned reader. The original timeline,
switches and experiment proposals remain unchanged. Compare `support_switches`
with `switches`. Each case records a separate `support_candidate` timeline
and `typed_traces` by archive. The report and version 2 [design reservations](ProjectionReservations.md)
pin the exact bytes of `TypedSupports.py`. Preserve the source line endings.
A prior reservation without that pin cannot verify this candidate.

The rule considers only sketches assigned a plane by stream order. In the
ordinary Config-0 typed walk it reads the completed profile's `pd_f78`
component and joins `ff0.f00` to a unique preceding reference plane.
Both feature IDs, names and tagged record boundaries must agree with the
neutral model. The reference must be inside the completed profile. The
existing timeline must identify the prior plane. Missing or ambiguous
bindings stop the replay. No coordinates, feature names or byte offsets
select the candidate. See the [loader evidence](../../../re/solidworks/records/PrincipalSupportCandidates.md).

The recorded unsupported schema 1 reference curve may terminate the walk
after those complete records. Its location stays in the trace. No curve
body or later relationships are inferred. Explicit supports stay unchanged.
The candidate never replaces a public reader output or grants qualification.

Two fresh process runs per manifest at reader `2db4199026dc3` yielded
identical reports. The original ten saves and eight reversed-order saves
from batch `11352baf178e5e90` contained 26 fallback references. All matched
the corresponding reopened parents, correcting four errors and preserving
22 matches. Both support switches were recovered. Both curve switches per
manifest remained missed. A disposable four-design reservation reproduced
the same report and rule pin on restart. These are training and restart
checks only. Independent measurements and native acceptance remain open.
