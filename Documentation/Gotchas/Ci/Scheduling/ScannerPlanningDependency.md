# Independent scanners waiting for collection

Expected: independent security scanners start alongside test planning.

Observed: candidate [47071976744](https://github.com/TryUniCAD/Kit/actions/runs/47071976744) held every scanner behind 86 seconds of collection, fixture hydration and shard planning. Gitleaks then determined the queue tail.

Use a separate admission job for manual-audit source validation and queue priority. Depend on admission for scanners and planning, retaining plan dependencies for jobs consuming its outputs and retaining all final acceptance dependencies. Removing admission entirely would allow manual audits to compete with queued acceptance.
