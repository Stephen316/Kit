# Review runtime security audit repair

[Audit 46205230781](https://github.com/TryUniCAD/Kit/actions/runs/46205230781) found a missing dependency cooldown and two container configuration defects at source `5414982f2d7171f7cecfd9d5c716376dfd7c8a55`.

The webhook project now applies a seven-day dependency cooldown.
Its runtime SDK is pinned to `1.9.6`, published on 2026-11-04.
Version `1.9.7` was published on 2026-11-23 and did not satisfy that cooldown when this repair was prepared.
The regenerated lock retains exact package hashes and the cooldown configuration.

The review image now defaults to the existing non-root `node` account.
Its health check runs `codex --version` with a five-second timeout.
The production caller retains its explicit host UID, read-only filesystem, dropped capabilities and isolated writable mounts.
The trust exporter uses its fixed certificate destination without an argument-selected output path.

Review CLI inputs must resolve to regular files inside the working directory.
Runner channels must remain inside that directory or the fixed hosted-runner command directory.
GitHub routes and model names pass explicit grammar validation; effort, service tier and run identifiers cannot supply arbitrary command fragments.
Credentials use a fixed ignored private directory and retain their existing refresh-persistence behavior.
Offline context construction preserves supplied execution metadata without inventing a new deadline or fallback tier.
Related-source metadata is reserved before source admission, so a near-limit input remains bounded.

The webhook receipt now stores public source hashes as explicit `Path` and `Sha256` records.
The former filename-keyed value triggered `generic-api-key` because its filename contained `Token`.
That historical value exactly matches the SHA-256 of `ReadToken.py` at audit source `5414982f2d7171f7cecfd9d5c716376dfd7c8a55`.
The existing Gitleaks classification mechanism accepts only that public value at its anchored evidence path under the matching rule.
All other rules and the full-history audit remain enabled.
The queue workflow checks that an unrelated path and an unknown value still fail.

## Verification

On 2026-11-29, `uv 0.13.4` accepted the changed worker lock with `uv lock --check --offline`.
A fresh staged bundle ran under local workerd with the changed SDK and pinned Wrangler `4.169.0`.
Seven HTTPS scenarios passed: health, unsigned rejection, signed ping, ignored events, disabled dispatch, malformed JSON and oversized bodies.
Each response included Content-Security-Policy and Strict-Transport-Security.
The smoke used synthetic webhook credentials with dispatch disabled.
It used no app signing key, account authentication, model execution or paid service.

Seven real generated-coverage Git reconstruction cases passed after granting the fixture access to the task's object database.
Sixteen publication payload CLI cases, ten admission cases and seven validation cases passed locally.
The near-limit context CLI process case also passed with explicit source omission.
These exercise payload construction and process boundaries, rather than live GitHub publication.
Eleven additional production-process rejection probes covered external paths, symlink escapes, runner channels, route traversal and certificate-output arguments.
Ruff and steering passed; strict Mypy found no issues in 81 sources and Pyright reported zero errors with two injected Worker SDK source-availability warnings.
Pedantic Zizmor reported no workflow findings.

The updated disabled Worker was deployed as version `3d30d6c6-eb89-4bb3-a4e5-c6b75c7806ff`.
Live `/health`, unsigned webhook and signed-ping requests returned 200, 401 and 200 with security headers.
Dispatch remains disabled pending the protected default-branch rollout.

Checksum-verified Gitleaks `8.30.1` passed four real scanner controls.
The exact historical checksum and the structured receipt passed.
The same value elsewhere and a changed value at the evidence path remained detectable.
Scanning the historical receipt revision changed from exit `1` before classification to exit `0` afterward.
The complete local history scan exceeded its 90-second limit, so complete history verification remains a remote audit requirement.

Checksum-verified Trivy `0.74.0` passed all 27 Dockerfile configuration checks with zero failures.
Gitleaks also reported no findings in the current `.github` configuration tree.

The local Docker daemon was unavailable.
Image build, image health-check execution and the repaired remote security audit remain separate verification requirements.
These local smoke results do not establish live review acknowledgement, review completion or approval.
