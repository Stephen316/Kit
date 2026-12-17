# Extrusion qualification intent

`FreezeExtrusion.Freeze(path, batch, recipe, exclusion_tokens, source_pins)` writes a new intent for a retained extrusion candidate and two compiled cases. It records the candidate digest, build and revision pins, source pins, and the supplied exclusion tokens. It recomputes control tokens and rejects overlap with the exclusions or the other case. The destination must be new.

The caller must supply the complete frozen exposure registry, including all training and retained challenge evidence, bind its source pin to the actual registry, and enforce exclusive ownership and freeze-before-capture ordering. This file alone cannot prove those conditions, authorize native capture, or qualify or publish a rule. Later validation must verify the intent and capture evidence independently.

A fresh Python process wrote an intent from the 2026-12-17 challenge batch with a synthetic exclusion token in a temporary directory. This smoke check did not establish independent native evidence or exercise an exposure registry.

`QualifyExtrusion.Qualify(path, intent_sha256, rows, check_owner)` consumes the two reserved capture rows in order. It verifies the caller-pinned intent, checks the complete case evidence against the frozen exclusions and the other capture, reads the native reopened extrusion and owner-local dimensions, and requires field variation. `check_owner(intent_sha256, tokens)` must raise if any token has lost its reservation or has been exposed; it is called before comparison and again before return. The caller must implement this check against the live authoritative registry and enforce capture ownership. The returned field qualification is not publication or native conversion acceptance.

A separate Python process replayed an existing retained midplane control through the consumer and rejected it because its case did not match the frozen reservation. No fresh native capture was available for a passing qualification.

`ExtrusionReservations` stores inactive claims in a separate SQLite ledger. `reserve(path, pin)` checks the intent against the read-only frozen registry and reserves both case token sets transactionally; repeating the same intent resumes it. `admit(pin, index, tokens)` records verified capture evidence for a reserved case, and `check_owner` supplies the qualification callback. Conflicting claims and live exposure are rejected. Reservation does not authorize or perform capture. Dispatch must require the reservation before capture and coordinate with the exposure writer; two separate SQLite stores cannot atomically fence concurrent exposure updates. Recheck ownership before publication.

A fresh process used the existing frozen exposure registry read-only with a temporary ledger and the retained challenge plan. It confirmed same-intent resume, rejected a second intent claiming the same cases, and rejected an exposed case token. It made no native calls.
