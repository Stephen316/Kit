# Project draft bodies use the content identity

## Expectation

The Projects item ID can appear sufficient for both status and draft-body updates with `gh project item-edit`.

## Actual behavior

Status updates use the `PVTI_` project-item ID.
Draft-body updates reject that ID and require the `DI_` content ID.
The rejected body update leaves the existing status and body unchanged.

## Workaround

Read `ProjectV2Item.content` through GraphQL and select its `DraftIssue.id`.
Use that content ID for `--body`, and the project-item ID for status fields.
Read back both values after the update.
