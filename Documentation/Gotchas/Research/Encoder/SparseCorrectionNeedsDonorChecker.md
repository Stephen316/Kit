# Sparse correction runtimes need the donor checker

Expected: passing desktop import and source preparation proves a sparse reader-writer runtime contains its required code.

Actual: automatic codec promotion later invokes `python -m tools.Donors.CheckReplays` against generated source before qualification. The runtime can reach its native batch without the top-level `tools` namespace, then lose the mandatory donor gate during correction.

Retain the tracked `tools/` tree in the original runtime and every generated candidate runtime. The size preflight counts it. Do not remove or bypass the checker. The a383 research runtime populated the unchanged tracked tree before promotion reached that gate; its revision and clean status remained unchanged. Native ownership stayed with the existing controller owner.
