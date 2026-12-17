# Start-offset direction ownership

## Scope and evidence

Task `A08b-AutoResolve-OffsetOwnership` uses retained controller receipts and fresh-process native measurements only. No vendor calls or live ledger/guard edits are authorized or performed.

The [retained counterexample replay](../../automation/Acceptance/SwitchCounterexamples/README.md) leaves 95 observationally equivalent bits. This does not imply 95 possible typed owners. The old loader layout already identifies an authored signed i32 at `moFromEndSpec_c + 0x20`, read after the offset dimension for raw type 5. Raw types 4 and 5 normalize to offset-start type 3. See [Serialize.md section 2](Serialize.md#2-mofromendspec_c--confirmed).

The loader address `0x4bb900d0` refers to `sldmodu.dll` version `33.5.0.0053`, SHA-256 `6085754634f46ad2be29829548103eec2e38f8e789c7039468c5f7eaa96e28ca`. This task does not claim that address for version 34.4.1. The modern end-spec accessor table in [WarmPublicBodyAndRevolveFieldSources.md](WarmPublicBodyAndRevolveFieldSources.md) concerns end offsets, not this start owner.

## Deterministic owner

The pinned SDK's `Resolved/ReadBossStart.py` reaches the field through the configuration map, principal support, rectangle profile, Boss, end spec, and nested offset display. It validates the native parameter and cached copies, reads a signed i32 in `{0,1}`, then returns through the enclosing end spec, Boss and resolved-list footer. `ReadRectPart` exposes the result as `Boss.start_reversed`.

The research projection invokes that complete reader and checks that the Boss interval is exactly the public feature-record provenance interval. It uses `start_display.end` as the field boundary, never a marker-relative or end-relative constant. It records the actual four-byte span, from-spec and display object identities, parameter identity, value and source offset in separate verification receipts.

An attempted general learner integration failed closed when a retained case had no complete typed rectangle Boss. That integration was withdrawn. The existing switch learner and its 95 candidates remain unchanged. The separate ownership replay records verified and unresolved files individually, without enabling a rule for unsupported layouts.

| Field | Encoding | Owner | Meaning | Qualification |
| --- | --- | --- | --- | --- |
| `f20` after raw type 5's offset display | signed i32 LE, observed domain 0/1 | `moFromEndSpec_c` | start offset reversal | Bounded typed decoder and retained native readback; see the replay evidence |
| `f8c` | existing typed direction attributes | `moEndSpec_c` | extrusion direction reversal | Separate existing projection |

## Refuted shortcuts and limits

- Selecting the first of 95 bits is unsupported. Correlated geometry and presentation fields are not authored switch owners.
- `moEndSpec_c::getOffsetReverse` is an end-condition field, not the start direction.
- `moFromEndSpec_c + 29` is not a general field boundary. The variable nested display determines the boundary.
- The retained first discovery case includes `reverse_direction=true, offset_reverse=false`, so direction reversal cannot substitute for offset reversal.

The typed decoder result does not qualify every start condition or native version. Raw types 1, 2, 3 and 4, illegal-value loader repair behavior and a current-build traced accessor remain outside this bounded result. The historical loader branch remains **partial** as a cross-version general rule. No writer rule, production promotion or native conversion acceptance is claimed.

Replay procedure, exact pins, receipt hashes and measured agreement are recorded in [the bounded task register](../../automation/Acceptance/OffsetOwnership/README.md).
