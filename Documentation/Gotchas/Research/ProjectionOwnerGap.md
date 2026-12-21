# A failed archive reservation can leave an owner claim

Before the [combined reservation](../../Changes/Research/ProjectionScorePublication.md),
the scorer committed the owner before reserving archives. A SQLite trigger
aborting the archive insert left just the owner row at `753f957996`.
The same injected failure now leaves neither row. Preserve old stores and
resume only with the original owner evidence. Never clear a claim merely
because the score is missing.
