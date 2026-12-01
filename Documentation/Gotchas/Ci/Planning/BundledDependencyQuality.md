# Bundled dependencies lose their normal source boundary

Readable output left 57 CodeQL quality diagnostics in bundled React and scheduler
code in candidate 8e350914e2d05555fd1fd2138dedc0d949eaa1aa. Reformatting cannot
repair dependency implementation choices. The authorized classifier uses rebuilt
source maps and locked package identities instead of a filename exclusion.
Security and first-party findings remain blocking and original findings remain
visible. Unknown ownership and stale artifacts fail closed.
