# Fast investigator and repair dispatch

Investigator decisions and shared repair proposals explicitly request `--enable fast_mode -c service_tier="priority"`. The selected model, reasoning effort, authorization and cumulative reservation policy stay unchanged. `ProviderDispatch.json` records the effective command and requested tier for each call. An already-running provider request finishes with its original settings; subsequent calls use the checked controller's dispatch settings.

The installed Codex CLI 0.174.0 accepted the priority setting with strict configuration validation. Its authenticated model catalogue advertises the `priority` tier as Fast for both existing model selections. See the [official speed controls](https://learn.chatgpt.com/docs/agent-configuration/speed) and [configuration schema](https://learn.chatgpt.com/docs/config-schema.json). The request receipt proves which tier was requested; it does not prove a faster elapsed time or a server-served tier when the backend does not report that field.

The provider protocol regression checks the actual repair subprocess arguments. Native Windows process verification and live dispatch receipts remain required. A controller-only update retains applicable acquisition receipts when its intake and decoder/research inputs match; it does not renew exhausted analysis allowances.

Read-only native recipe inspection validates the written recipe data without importing unrelated Fusion executable routes. Native plan generation retains its existing executable-route validation. Recoverable tool import failures stay explicit and retain their pending decision and reservation for dispatch recovery.

Live execution from immutable `8eae2eb09dab5f2a0d13af84f983a0ebd458218b` recorded priority dispatch for investigator decisions and actual evidence-bound repair proposals. The first live shared-definition retry consumed six authenticated acquisition receipts and two reproduced cohorts, then returned `needs_evidence`; no candidate was staged. The source-pinned journal retains this outcome and every earlier charge.
