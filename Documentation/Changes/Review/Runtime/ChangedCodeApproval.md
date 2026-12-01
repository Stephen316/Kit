# Five-point changed-code approval

A completed adaptive diff review scoring 5/5 with no P1/P2 findings qualifies for
code approval even when excluded context leaves input_complete or scope_matches
false. It assesses supplied new and changed code, and publishes scope limitations.
It does not certify excluded source, generated reconstruction or native acceptance.
Incomplete execution, lower scores and blocking findings do not gain this exception.
Packet integrity, reviewer identity, live revision, CI and merge-queue gates remain.
The $1.20 run and $100 daily caps are unchanged.

The owner authorized this standard on 1 December 2026. Publisher process coverage
includes scoped approval with missing context, blocking findings and unfinished
execution. Remote execution and native queue acceptance remain pending.
