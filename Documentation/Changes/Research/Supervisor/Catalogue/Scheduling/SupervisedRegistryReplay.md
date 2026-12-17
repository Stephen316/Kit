# Supervised SOLIDWORKS registry replay

Enable both `registry` and `retained_replay` in the pinned completion
supervisor configuration. Keep its worker settings, guard snapshot and
output directory together. After the workers settle, the supervisor runs
[retained comparisons](RetainedRegistryReads.md) in four offline processes.
This includes the mirror graph and the registered tangent switch when available.
The supervisor writes a Replay directory keyed by the exact reader, runner,
registry, operation plans and source pins. Read Progress.json for counts by
rule, missing rules and unsupported recipes.

The worker checkpoints every 16 comparisons under an exclusive SQLite lock.
After interruption the supervisor verifies the ordered prefix against the
current comparison plan and receipt digest before continuing. A repeated
failure at the same checkpoint stays held. A changed receipt also stays
held. For direct recovery, append `--resume` to the original DecodeRegistry.py
command with its existing output path. Never remove an active owner's lock.

At `2114675efb` an isolated supervisor replay stopped after 32 comparisons,
resumed to 64 with the first file unchanged and refused a modified receipt.
This verifies restart behavior only. Drained research comparisons do not
establish independent qualification, complete semantics or native acceptance.
