# Structured decision argument ordering

Expected: an output schema alone gives the investigator enough context to select a tool and its arguments.

Observed: the initial live run executed failure grouping and source search.
It then selected note creation three times while its rationale described reading source.
The host rejected all three requests and stopped on repeated errors.
The prompt supplied tool descriptions without argument schemas.
Canonical JSON serialization also placed arguments before the tool discriminator in each output-schema branch.

Include exact argument schemas in the model input.
Preserve tool-before-arguments order when writing the output schema.
Keep canonical hashing for the charge, input, response and result records.
Retain rejected decisions and their charges.
Verify actual model behavior separately from protocol-fixture success.

See [investigator evidence](../../../../re/automation/Acceptance/ResearchInvestigator/Evidence.json).
