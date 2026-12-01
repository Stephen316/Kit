# Review runtime security repair

Production Docker flags live in `Runtime/DockerFlags.py`, shared by the model
runner and `RuntimeSmokeTests.py`. The image uses USER node and a client health
check. Runner-owned private tmpfs supplies HOME and TMPDIR; auth/output remain
writable and sources remain read-only. The trust exporter writes a fixed filename.
No scanner rules or isolation gates are removed.

The Linux smoke builds the real image and checks production mounts, ownership,
verified service TLS and client startup. It requires Docker and skips other
platforms. Its unique basename avoids the other container suite's pytest import
collision.

Historical evidence: [audit 46205055765](https://github.com/TryUniCAD/Kit/actions/runs/46205055765)
on `89657f8` passed the container smoke and Bandit, Trivy and JavaScript CodeQL.
Process probes at `9a12a61abcd43844fdba92f48ae044bb7d589c9c` passed shared flags,
trust export and direct MCP container execution. These are historical revisions;
current-head cross-platform collection, Linux execution, security scans and native
queue acceptance remain required. Authenticated model execution is not claimed.
