# Working hole support cycle attachment

`WorkingHoleSupport.Attach(learning, support_challenge, run, save, hash_file)`
attaches a prepared hole support challenge to a working run. The challenge
contains the pinned plan, its digest, `status: prepared`, the relevant source
SHA-256 values and `capture_authorized: false`. The optional
`learning.hole_support_owner` supplies the dedicated owner profile; absent,
disabled or zero-budget profiles hold without starting the cycle.

When the pinned owner explicitly enables qualification capture, the attachment
checks its config and source revision and starts `RunHoleSupportCycle.py` from
that exact clean capture checkout in a fresh isolated Python process. The child
revalidates the plan through `HoleSupportOwner.Prepare` before calling the
supervised cycle. The attachment advances only on distinct ordered role
progress, makes at most five child calls, and stops on a hold, repeated progress
or a qualified candidate. Qualified evidence is reread and pinned under the
owner directory before the working artifact is saved. The attachment does not
change owner authorization or publish a production rule.

Offline verification confirmed the disabled attachment and real isolated
entrypoint hold without native calls. A synthetic clean capture checkout with a
stub child confirmed revision binding and duplicate-progress refusal; it did not
start SOLIDWORKS. The positive authorized native path remains untested.
