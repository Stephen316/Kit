# Current model serializer anchors and unresolved owner join

**Partial static evidence only. CAD acceptance is unmeasured.**

Target: SOLIDWORKS 34.4.1.1011 model module, SHA-256
`2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`.
All addresses below are preferred virtual addresses for this exact target.
No historical version-33 addresses were admitted.

## Authenticated primary RTTI roots

The host independently matched each type descriptor, primary complete-object locator,
hierarchy descriptor and vtable pointer. Slot 5 points to an executable procedure entry
with an unambiguous PE exception-directory boundary.

| Class | Complete-object locator | Primary vtable | Slot-5 method |
| --- | --- | --- | --- |
| `moExtrusion_c` | `0x4d32a928` | `0x4cf3a468` | `0x4bb10930` |
| `moEndSpec_c` | `0x4d32a828` | `0x4cf3a3d8` | `0x4bb0f540` |
| `moDisplayDistanceDim_c` | `0x4d3707c0` | `0x4d2501a0` | `0x4c82ee40` |
| `moLengthParameter_c` | `0x4d34faa8` | `0x4d120bc0` | `0x4c175bd0` |
| `moNodeName_c` | `0x4d2e7950` | `0x4cd89e98` | `0x4c177890` |

The final root snapshot digest is recorded in [Acceptance.json](Acceptance.json), with its native REA PE-identity evidence ID.
The table records independently authored PE structure facts, not native REA procedure evidence.
Current archive dispatch must still corroborate the serializer role of slot 5.

## Focused field evidence

The four-procedure process proof returned 12 extrusion member accesses, 78 end-specification
accesses, 14 distance-display accesses and 11 length-parameter accesses.
Only 64 of the 78 end-specification accesses were returned to the caller; truncation was explicit.
The complete immutable local dossier remains private.

The length-parameter method has these typed imported archive reads:

| Call site | Imported primitive | Width | Direct owner-member argument candidate |
| --- | --- | --- | --- |
| `0x4c175cb2` | `f64` | 8 bytes | `+0x58` |
| `0x4c175d25` | `u8` | 1 byte | unresolved |
| `0x4c175d3e` | `f64` | 8 bytes | `+0x60` |

Source evidence is the baseline length dossier
`direct-db309f8b286f8ff644d193c4051ee16984e5ca28e4b136c86bce0c1dafad50fb`.
Primitive widths come from current PE import symbols, demangled locally, and joined to direct high-p-code call sites.
They do not establish units, driving status, branch execution, stream position or a constructive field rule.

The final data-reference delta separately rechecked the current end-specification procedure,
its member accesses, numeric predicates and the PE-authenticated primary slot-5 reference.
Its source hashes and direct evidence IDs are recorded separately from the earlier four-procedure proof.
The final host filters native data-reference types and labels curated PE edges with their actual provenance.
No direct script result is presented as native REA analysis.

## Exact remaining edge

The authored [end-owner lead](../../solidworks/WriterResearch/Display/EndOwner.md) identifies
the display reference under `moEndSpec_c +0x18` as the ordinary active distance route.
The static anchors do not establish which dynamically allocated display instance belongs to
the retained failing extrusion, or which length-parameter instance its inherited parallel-distance route selects.
That active display-to-driving-parameter join is **not found** for the failing case.
The named parameter, the two display caches and alternate-value branches must remain distinct.

Parent next steps are deterministic owner-chain replay across the three retained controls,
then an archive-cursor/object-identity/runtime join under the parent's native ownership.
Do not expose withheld values to discovery or promote a comparison literal to a version gate.
No decoder rule or production support was added.

## Attempt boundary

The conservative ledger totals 24 actions across failed setup/provider attempts, the baseline
proof and the final five-action source delta. The final store contains five admitted actions
and one queried procedure; the baseline contains eleven actions and four queried procedures.
These are separate retained source revisions, not a reset of the same investigator journal.
The original 131 model charges remain unchanged; this task made zero live model calls.
No further analysis actions were performed after this boundary.
