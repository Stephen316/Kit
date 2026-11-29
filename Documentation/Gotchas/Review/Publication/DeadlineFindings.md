# Approval expiry must preserve request metadata and completed findings

An expired preparation formerly raised before writing the selected request artifact.
The completion job then lacked the revision metadata required for its native failure report.
Preparation now records the verified request and selected output before enforcing its remaining budget.

Publication formerly rejected COMMENT and REQUEST_CHANGES together with late approval.
An expired budget now closes the approval gate while retaining non-approving findings.
The publisher checks the budget again immediately before an approval request and downgrades to COMMENT if it expired during publication setup.
Model execution still stops at its reserved deadline; completion and reporting can run afterward.

Two added production payload CLI scenarios cover advisory and blocking findings after expiry.
Their remote execution and actual GitHub publication remain separate acceptance stages.
