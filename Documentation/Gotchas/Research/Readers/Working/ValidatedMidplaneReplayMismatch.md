# A validated midplane lookup is not an executable replay

`GapKnowledge.py use` cannot run the midplane rule, for the reasons below. Use
[RunRuleReplay.py](../../../../Changes/Research/Working/RuleReplayOnOriginalParts.md),
which takes the entry point from a reviewed binding and lets the rule enforce its
own class and schema scope on the source bytes.

The real `source-owned-midplane` record validates and looks up when explicitly
requesting `disclosed_disjoint` evidence, but the stored record has no
`entry_point` and does not pin `ClassIdentity.py`. `GapKnowledge.use` rejects
its extra `restrictions` condition before reaching the entry-point check.
The stored schema condition is `[64, 192]`, while `use` supplies a scalar
class schema; exact-type lookup rejects a scalar such as `192`. The disclosed
`HeldDepth` read reports operation schema code `192`, but a direct
`ClassIdentity.identify_class` call for its extrusion held with
`typed_owner_not_reached`, so that does not prove its class schema. The existing
midplane `observe` accepts source bytes and returns no owner ID, whereas the
current entry-point contract supplies the document.
Do not assert the condition list as if it were the observed scalar, execute an
unpinned entry point, or invent a restriction proof.

A Linux run of `RunRuleChain.py --prepare` for the retained midplane record
returned `validated` and an accepted `disclosed_disjoint` lookup. The real
`GapKnowledge.py use` command on the pinned `HeldDepth` read returned exit 1:
`use cannot derive extra conditions from a finished read`. A lookup with schema
`192` refused the expected list/scalar mismatch; a write lookup and the default
blind lookup also refused. This evidence is disclosed, not blind.

To make `use` itself accept this rule, its owners must define and verify
observed schema and structured restriction evidence, bind a source-owned
entry point and exact owner, pin its resolver and implementation, and rerun
and repin evaluations rather than rewriting historical evidence. The existing
repair claim names only source, grouped gap and field, not an individual
owner, so attribution for a group containing multiple owners also requires an
owner-aware gate contract. Failed or interrupted replay must remain held, not
reuse an earlier success. Native acceptance remains unestablished.
