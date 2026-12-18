# Resume frozen blind control observations

`BlindControlResume.ReadRole` reads a frozen control role from the native owner's
claims, admissions and pinned reports. It checks case and plan identities, the
snapshot, host and build, archive hashes and native reopen evidence. Register its
training evidence tokens before calling `Consume`; `Consume` checks validation
isolation and challenges the learner against the frozen target shape. The owner
request must carry the frozen planner digest and the discriminator returned by
`RequestKey`. The result is a candidate and does not publish a rule.

The existing progress capture policy does not yet admit P03; owner integration
must supply that capability and independently pinned report hashes. An offline
smoke rejected a missing owner claim and a modified freeze. The shared learner
was exercised separately with retained P03 evidence and a simulated exposure
partition. No complete native-name owner receipt or end-to-end qualification was
available for this change.
