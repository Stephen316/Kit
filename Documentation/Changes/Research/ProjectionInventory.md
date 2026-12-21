# Projected sketch inventory review

Run [parent contrasts](ParentContrasts.md) on a pinned training manifest.
Inspect each case's `inventory_review` alongside `typed_traces` for both
reopens. The private scorer uses the same comparison. Changed rule pins
require a fresh reservation.

The prediction starts with the projected curve candidate and includes
[origin ancestry via the profile](SketchOriginDependencies.md). A conflict
with an existing input holds the expansion and appears in `origin_conflicts`.
The raw graph, direct edges, previous difference list and projection scores
remain available unchanged. Compare the active measured names and parent
lists against `predicted`. Only [identified empty managers](../../Gotchas/Research/ExplodedViewInventory.md)
can appear in `empty_manager_candidates`. The remaining differences stay
in `unresolved`. The two saves must agree on this review.

Two process replays with reader `2db4199026dc3` gave identical reports for
five original and four reversed training cases, two archives apiece.
Each had one empty manager candidate and zero other differences after
expansion. An injected incoming edge, outgoing edge, changed provenance id,
suppression, rename, unavailable manager schema and missing reader helper each left an unresolved row on the face pair.
The reservation replay rejected duplicate training and repeat streams and
a stale catalogue. These comparisons concern parent lists only. They do
not establish direct ancestry for inherited links, independent validation,
or native conversion acceptance.
