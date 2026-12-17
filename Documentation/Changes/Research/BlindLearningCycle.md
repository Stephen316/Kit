# Frozen blind learning cycle

`BlindCycle.Run` advances the frozen P03 controls by at most one guarded capture
per invocation. It verifies source pins, keeps a durable local training exposure
record, freezes the training candidate, and only then admits validation. It
compares qualified fields to that frozen candidate before projecting them onto
hash-pinned working owners. Qualification attempts are recorded before validation;
a failed or interrupted attempt is held for owner recovery. A zero budget returns
without filesystem access.

The global exposure store is opened read-only. The training exposure record is
local to this cycle and does not register evidence for other workers; callers must
preserve it and coordinate exposure across those workers. Results remain research
candidates and do not publish decoder rules or establish native acceptance.

Offline verification used a real frozen planner input and exposure store with a
simulated owner. Four invocations advanced the four slots and matched a frozen
model. A mismatched validation model was held, and the failed qualification could
not repeat. No native capture was started and the complete owner receipt path was
not exercised.
