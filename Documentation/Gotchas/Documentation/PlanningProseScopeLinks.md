# Prose claims do not define scope-link task identities

## Expectation

A task claim in an owning register appears sufficient to reference that ID from `ScopeLinks`.

## Observation

The planning generator preserves prose claims, but its scope-link validator accepts task IDs from the task index, parsed table rows, delivery snapshot and SDK task list.
The circle repair's prose-only `A08c-CircleDriving` claim therefore failed with `Unknown scope or task in scope link` when the combined candidate rebuilt the views.

## Workaround

Add an explicit `ExtraTasks` definition that preserves the existing owner, source, delivery PR and unfinished exit conditions.
Then rebuild and check the planning views.
Do not transfer ownership or claim completion to satisfy an identity check.

See the [combined capture pin](../../Changes/Research/Workers/SolidWorks/Operations/CombinedCapturePin.md).
