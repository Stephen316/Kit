# Live webhook and hosted review deployment

Merged implementation `8e6feaca7855b83d9b916168739249e0e69d2ff4` is deployed.
Cloudflare Worker version `83279916-a626-4319-8b71-8cad447fe286` admits signed collaborator mentions and dispatches the protected default-branch workflow.
Both repository activation flags are enabled; the legacy Actions comment dispatcher yields to the Worker.
The endpoint's `/health` response is `ready`.

Cloudflare verifies webhooks, checks authorization, acknowledges comments and dispatches jobs.
Standard GitHub-hosted Actions runners execute the account-authenticated model and publish reviews.
GHCR stores the runtime image and does not execute review jobs.
No always-on runner, paid Worker runtime or reserved runner was provisioned.

## Credential boundary and public image

The owner explicitly authorized enabling public package publishing and publishing only the reviewer runtime image.
Its source is the protected implementation revision above and both recorded build-input hashes match that revision.
The Dockerfile copies only the certificate-export script, installs the pinned public client and selects the non-root account.
The immutable image is `ghcr.io/tryunicad/kit-review-runtime@sha256:0dd1d45612d5833955f12b92b7c69dbad5eb10577d9f67e6f00de64457c3d1f2`.
Anonymous manifest access succeeds and the returned bytes match that digest.
The published image configuration contains only PATH, public runtime versions and public certificate paths.

Account authentication stays in the protected GitHub environment and enters the isolated container through an execution-time mount.
It is absent from the image build inputs and public image configuration.
The app signing key and webhook secret remain encrypted Worker secrets; account authentication is not stored on Cloudflare.
Public image downloads grant no account access or permission to start a review.
GitHub can reach the public webhook, but a valid signature and live collaborator authorization are required for review dispatch.

## Actual process evidence

The [first trial](https://github.com/TryUniCAD/Kit/actions/runs/46255782018) reviewed temporary PR #401 at `4b9398aa460e8a3fab11388f4a62bdf417b084ac`.
Its [mention](https://github.com/TryUniCAD/Kit/pull/401#issuecomment-7254910734) received an app acknowledgement after three seconds and the workflow was dispatched after five seconds.
The model step completed in nine seconds using the configured priority service.
The native review arrived after 159 seconds and included two actual inline P2 conversations, a score of 3/5 and a failed app check.
Credential persistence and all four workflow jobs passed; the completed workflow was recorded after 200 seconds.
The findings correctly identified stale fixture instructions and missing generated-source reconstruction evidence.
The fixture is repaired separately and must never merge.

The [second trial](https://github.com/TryUniCAD/Kit/actions/runs/46255982588) reviewed open PR #383 at `6c77c8065381dae493460a1d843ec4c304589198`.
Its [mention](https://github.com/TryUniCAD/Kit/pull/383#issuecomment-7254937575) received an app acknowledgement after four seconds.
The native review arrived after 164 seconds with blocking findings and the workflow completed after 196 seconds.
These are observed successful runs, rather than a guarantee of free runner scheduling latency.

The [third trial](https://github.com/TryUniCAD/Kit/actions/runs/46256777293) reviewed conflicting PR #398 at `cc22eadb06daa508b51b2b4f513298ad95f3f33f`.
It acknowledged the [mention](https://github.com/TryUniCAD/Kit/pull/398#issuecomment-7255047014) after four seconds and published its native review after 160 seconds.
The hosted runner pulled the exact public image digest above, completed image setup in 20 seconds and model execution in 11 seconds.
All four workflow jobs passed; findings correctly blocked approval and retained the conflict gate.
The complete workflow was recorded after 197 seconds.

The [machine-readable receipt](CloudflareLiveDeployment.json) binds deployment, requests, revisions and outcomes.
The first trials exercised the trusted image-build fallback while package visibility was private.
Cached-image use is verified by the third trial.
A [clean trial](https://github.com/TryUniCAD/Kit/actions/runs/46258676465) submitted an actual native `APPROVED` review on fixture head `be50a9f8c90c19ee52e45604c417bfae8b4b46d9`.
Its [mention](https://github.com/TryUniCAD/Kit/pull/401#issuecomment-7255310187) produced complete coverage, no findings and a score of 4/5.
The native approval arrived after 160 seconds.
A trusted rerun completed the older cancelled aggregate on that unchanged head before this trial.
This rerun exercised the clean approval path without bypassing checks; it does not deploy the permanent aggregate repair.
The [draft reassessment](https://github.com/TryUniCAD/Kit/actions/runs/46259049427) reviewed the same fixture head after its draft transition.
The bot dismissed its previous native approval and submitted a neutral review because drafts cannot qualify for approval.
It published after 153 seconds with complete coverage, no findings and a score of 4/5.
The completion reaction and all four workflow jobs passed; the workflow completed after 189 seconds.
The disposable fixture was then closed without merging; its branch and evidence remain available.
The first complete 4/5 clean assessment exposed an older cancelled CI aggregate that still blocked approval after its replacement passed.
The [superseded aggregate repair](SupersededCiReceipt.md) fixes that secondary gate; it remains a separate deployment requirement until accepted.
These live trials verify finding publication, clean approval and approval withdrawal.
They do not deploy the aggregate repair, complete the parent reviewer scope or establish queue acceptance.
Native project synchronization remains pending because project access is unavailable.
