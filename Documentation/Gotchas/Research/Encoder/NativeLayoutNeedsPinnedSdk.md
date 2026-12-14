# Native layout workers need an explicit SDK path

Expected: invoking a worker script from a pinned research checkout also selects that checkout's SDK.

Actual: Python can import an installed `convert` package before the research worker has inserted its checkout's `src`. The original native-layout worker relied on the interpreter environment; its discovery graph passed, but that did not by itself bind SDK imports to the declared tool revision. Container codec qualification independently used the exported pinned checkout and is unaffected.

Native layout assessment now inserts its own checkout's SDK path before imports and verifies the imported module origin. It refuses an already loaded SDK from another checkout. The next durable receipt must be produced through this pinned worker; historical receipts remain historical evidence rather than current qualification.

The sparse reproduction also exposed the already documented [shared planner import closure](../../Git/SparseResearchPlannerImports.md): the route registry imports Fusion Study Python helpers even for a native SOLIDWORKS carrier assessment. Candidate sparse patterns now include those tracked scripts and count their size before staging.
