# Working start-offset reversal

In the strict SOLIDWORKS working reader, call
`WorkingOffset.Project(document, source, source_sha256)` to attach
`offset_switches` to the read receipt. It emits per-owner observations for
the supported rectangle Boss offset start. The projection uses the same
complete typed reader as the [retained offset registry comparison](../../Readers/SolidWorks/FeatureOwnership/TypedOffsetRegistryComparison.md).
The saved native object ID, feature name, and feature interval must agree
with the working document. The signed i32 `moFromEndSpec_c.f20` follows the
variable-length start display. The record preserves the field span and its
typed start, display, and parameter identities. It checks offset magnitude
and sign against the strict feature and records extrusion direction separately.

A wrong source SHA-256, changed feature provenance, or unsupported offset
layout holds the individual observation. An ordinary plane-start Boss yields
no offset switch. The observation remains provisional and grants no registry
admission or native acceptance.

At `329540e52c8729c8be81fe7826cb97ea5cf24237`, an isolated process used the
working SDK at `9a69314af94f9a928fee8829eb5d3a48f636e751` on 42 archives
with SOLIDWORKS 34.4.1 readback. The sample comprised three cases reserved
by the switch counterexample replay, one case selected from the typed
comparison to exercise reversal, and two separate working files. The
`(offset_reverse, reverse_direction)` counts were 33 `(false, false)`,
5 `(false, true)`, and 4 `(true, true)`. The typed field matched all 42
readbacks at absolute byte positions 16734, 16806, and 17118. A changed
source pin and a shifted feature span refused transfer. An ordinary blind
Boss emitted no observation.

The [crossed-offset challenge](WorkingOffsetChallenge.md) prepares the
missing reversed-offset, forward-extrusion control when a strict working
offset read supplies typed evidence.

All 95 alternatives from the held counterexample result also agreed with
this sample. None begins at the typed field's actual feature-relative byte
4744. The retained result SHA-256 stayed
`bbc35b9e8270ed3502754ed1b7e3d0d0ad849150cca857a2ca2eb41921db7ba9`.
The process evidence SHA-256 was
`47ecda287880b126e5ccce3f808fdb4349947aa38be8712dd18466e7a6a61753`.
No SOLIDWORKS process started. This scope leaves the `(true, false)` native
contrast and additional start layouts unverified.
