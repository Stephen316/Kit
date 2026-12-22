# Check projection tool isolation before a charge

For a multiple-choice [training decision](SupervisedProjectionAdvice.md), include an `isolation` object in the approved provider configuration with an absolute `path` and the raw record's `sha256`. Keep the record outside the ledger. The operator must independently verify a full outbound request for the approved host, CLI and settings. Inspect the top-level tools and every additional tool declaration inside the request input. Do not infer the result from disabled flags or successful advice events.

The reviewed JSON record has exactly these fields.

- `schema` is integer 1. `provider_sha256` identifies the approved executable.
- `dispatch_sha256` is the Investigator Storage digest of the complete Transport provider_dispatch result with Path("."), the direct executable path, gpt-6.1-terra, low and projection enabled. Only decision-specific file locations are normalized.
- `environment_sha256` is the same digest of the exact case-preserving environment passed to the child. See the directory and system variable allowlist in projection_launch. Never publish environment values. `cwd` is the root of the decision directory's drive.
- `tools` and `additional_tools` are both empty lists and `tool_choice` is the string `none`. Missing or ambiguous observations are ineligible.

The profile is checked before a new charge, at dispatch, after the process and when reusing an answer. Changed profiles hold the item. Charges already committed remain spent. Zero or one eligible pair stays deterministic. Preserve the same ledger on restart.

This trusts operator review of actual tool availability, installation and account configuration. A digest alone cannot authenticate that review or detect changes to files under unchanged paths. The observed 0.179.0 command advertised tools and used automatic choice. It remains ineligible. No live request is authorized by this procedure.

On Windows, eleven standalone process scenarios and 25 supervisor scenarios
ran twice each using a managed executable fixture and synthetic isolation
records. Twelve missing, changed, malformed, incompatible or tool-enabled
profiles produced zero charges and zero invocations. A valid recommendation
reused its single charge on restart. Altering the isolation record after
the first answer held that result without another invocation. The fixture
exercised the decision protocol only. No live model or CAD call was made.
