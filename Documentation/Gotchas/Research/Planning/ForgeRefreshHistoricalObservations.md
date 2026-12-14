# Forge refresh must preserve historical observations

## Expectation

Refreshing the planning pull request snapshot retains earlier base and head identities, history links and prior observations while recording the newer state.

## Actual behavior

The inherited consolidation snapshot retained all baseline pull request rows but omitted fields from 31 earlier observations, including the nested previous observation for PR #121. Four superseded rows also had different later head or base identities, and six more rows had changed state, so their earlier observations could not safely be presented as current.

## Workaround

Keep each exact baseline row under the snapshot's existing `PreviousObservation` structure and restore its direct history evidence links where present. Retain the newer top-level observation and status. Rebuild the planning views and verify the unchanged trusted generator against both revisions. The older observations remain historical; they do not assert current PR state or approval.
