# Sketch research consolidation

This change combines the sketch promotion, identity inventory, creation-order,
correlation and owner-scope research from PRs #546, #547, #549, #550 and #551.
Their original commits and recorded findings remain in the history. The planning
sources retain the separate task claims, and the generated planning views combine
both branches' records.

The work remains research: native-to-archive identity, full sketch semantics,
production promotion and CAD acceptance are not established. The source PRs'
individual evidence and operational prerequisites remain applicable.

Verification for this consolidation: all five source tips are ancestors of the
combined revision; the planning generator and its freshness check passed, and
`git diff --check` passed against the fetched main revision. These checks do not
replace current-head CI, configured review or merge-group acceptance.

Native source pinning now reads the revision's objects in one Git batch while
retaining individual working-tree byte comparisons. This avoids repeated Git
process startup during each preparation; it does not cache source validation.
The original process timeout and source admission requirements remain in force.
