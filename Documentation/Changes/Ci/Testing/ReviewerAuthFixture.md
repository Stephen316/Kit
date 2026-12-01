# Deterministic reviewer authentication fixture

The native reviewer container check now receives a controlled HTTP 401 from
an ephemeral local fixture instead of depending on public API routing with
an invalid key. The fixture uses the pinned real Codex client and the
existing production container arguments with only its test provider endpoint
changed. Container access uses the existing host-gateway fixture pattern.

The assertion requires a completed HTTP rejection, a nonzero client exit,
reader initialization and tool discovery, no source reads and no review
output. Timeout, connection failure or a different response do not pass.
The independent production TLS and read-only mount checks remain required.
No real account credential is used or published.

Queue candidate `22123829bf5ae2413478de4f73728fcf93c0fdb5` failed because
public WebSocket connection errors did not establish authentication rejection.
The pinned CLI 0.171.0 fixture and existing bundle process passed locally.
Native Linux Docker acceptance remains pending because local Docker is
unavailable; a new candidate must pass the unchanged container gate.

The follow-up queue candidate `a564970cee8684f3d4a8e81c406fa482aa33ca10`
reported `js/user-controlled-bypass` at the environment-controlled container
suite branch and an unused `spawnSync` import in `RunBundle.cjs`.
The container suite now has the explicit `RunContainer.cjs` entry point;
`ContainerTests.py` invokes it unconditionally. The shared bundle exercise
always invokes its supplied container check. Environment input no longer
decides whether that entry point runs authentication or isolation checks.
The unused import is removed. Authentication assertions, TLS checks and
read-only mount coverage are retained.

The ordinary bundle process passed locally after extraction. Native Docker
and candidate CodeQL acceptance remain remote gates; neither is claimed
from the local process result. The failed job retained no SARIF artifact,
and its analysis was not available from the code-scanning API.

[CodeQL failure](https://github.com/TryUniCAD/Kit/actions/runs/46431374379/job/141892894366)

The startup ledger check validates its mandatory manifest header separately
from event records. It requires initialize and tool discovery, admits only
those two event shapes, and rejects source-read records. The shared check
is exercised against the actual Reader subprocess before and after a source
read, with a separate wrong-manifest rejection. This corrects the header
being mapped to an undefined event in the container fixture.
