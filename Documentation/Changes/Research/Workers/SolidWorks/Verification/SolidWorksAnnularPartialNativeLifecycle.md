# SOLIDWORKS partial annular native lifecycle

The sealed native 135° annular source passed the exact inventoried
driver edits and restore through SOLIDWORKS 34.4.1.1011. The radius
edits were 4.5 mm and 7.975 mm, the height edit was 10.45 mm, and
the revolve angle edit was 67.5°. Independent geometry checks and
driver ownership passed. The restored part was saved with zero
errors or warnings.

The first final reopen measured the expected restored geometry.
Its owned application missed the shutdown grace and required forced
cleanup. A separately bracketed read-only retry reopened the same
saved bytes after verifying every prior author, edit, restore and
archive hash. The fresh process rebuilt the expected one-body
554.0002295064751 mm³ shape and exited without forced cleanup or a
window-close request. The existing lifecycle verification then passed.

This covers a vendor-authored source and its native lifecycle.
The earlier mixed batch refusal remains intact. SDK and public
conversion qualification remain open.

[Exact phase, archive and process evidence](../../../../../../re/solidworks/measurements/2026/AnnularPartialNativeLifecycle.json) ·
[Separate source authoring witness](SolidWorksAnnularPartialSourceAuthoring.md)
