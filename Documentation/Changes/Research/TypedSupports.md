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

The typed walk stops before the next feature after the final fallback
profile. The profile must end at that tag, all observed objects must
be closed, and the next feature must start at the corresponding neutral
boundary. The trace records this deliberate stop. Earlier parser failures
propagate. A later unsupported feature cannot invalidate a complete
profile merely because its class differs from a reference curve.
No later relationships are inferred. Explicit supports stay unchanged.
The candidate never replaces a public reader output or grants qualification.

Two fresh process runs per manifest at reader `2db4199026dc3` yielded
identical reports. The original ten saves and eight reversed-order saves
from batch `11352baf178e5e90` contained 26 fallback references. All matched
the corresponding reopened parents, correcting four errors and preserving
22 matches. Both support switches were recovered. Both curve switches per
manifest remained missed. A disposable four-design reservation reproduced
the same report and rule pin on restart. These are training and restart
checks only. Independent measurements and native acceptance remain open.

The boundary correction preserved all results above, including the stop
offsets. Two new runs per manifest agreed byte for byte. In two passes
over 12 additional exposed saves from split-line projection, surface cut,
surface thicken cut and surface flatten, all 12 fallback links matched
the sole reopened parent and preserved the original choice. These cases
exercise traversal beyond the original family. They do not distinguish
plane selection from creation order. Corrupting the profile tag, support
tag or reference tail in memory on both face projection saves stopped
all six reads. A disposable two-design job stayed disabled. Re-freeze
the changed rule before a new independent experiment.
