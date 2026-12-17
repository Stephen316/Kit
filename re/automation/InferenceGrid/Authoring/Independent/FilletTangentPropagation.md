# SOLIDWORKS fillet tangent propagation field

Confidence: partial for the scoped constant-radius fillet. The local
`Fillet_c` object keeps the propagation switch at memory member `0x81c`.
In installed SOLIDWORKS 34.4.1.1011, `sldMoPartu.dll` SHA-256
`4782d21bb6a6f8d42da13cf283af53429de5f0324cbcc2732db5aa344d951487`, the
exported propagation getter at `0x18016b280` and setter at `0x180170e40`
read and write a signed 32-bit member at that address. The primary
`Fillet_c` vtable at `0x180476830` maps slot 5 to `0x1802701d0`. The
store path takes the low byte of member `0x81c` at `0x1802703ec` and
writes it at `0x1802703f6`. The load path reads an unsigned byte at
`0x18027112b` and widens it into member `0x81c` at `0x180271135`.
The preceding calls at `0x1802703e6` and `0x180271115` own the `f870`
list. The applicable save sequence includes the neighboring overflow
word and local empty reference fields. The scoped reader finds a unique
empty `suObList` in that sequence after the typed radial owner and
before the face reference, within the exact `Fillet_c` feature boundary.

REA pinned the installed loader family. PE export and RTTI inspection
and local disassembly established the accessor and serializer links.
No vendor binary or disassembled output is retained by this finding.
The older learned-bit route is documented in
`Documentation/Changes/Research/Supervisor/Catalogue/Scheduling/TangentSwitchReadback.md`.

The comparison used frozen baseline
`7467f4220b5fa878c675521ec0845996ab0292af065ceb19d8d5c061ef3fb0bd` with
guard snapshot `4a0bdd64abbba8659c31f9ebca841cb93c6e5f2c7ee7912316c593f4e1d96f8a`.
All 96 tokens were owned exclusively by training. Derivation used
`solidworks:0a7433bd88dc597e` and `solidworks:17e47e13596cae80`.
The four cases withheld from derivation were
`solidworks:1b5b0e1416243f8f`, `solidworks:1f6c38ee243c9aec`,
`solidworks:2e75f264fc646a16`, and `solidworks:2ffc8d2a0225c856`.
Each case reopened five native saves, including the tangent switch and
radius or unit edits. All 24 true and six false flags matched. The
observed record-relative byte positions were 2768 and 2910. The parser
locates them from the typed list and neighboring serializer sequence.

The guard admitted three fresh inactive request plans with the existing
constant-radius seed. The source-only parser does not require the
older candidate receipt or a recorded part name. The adjacent-tangent
fixture and its owned author and fresh reopen dispatch are available in
`TangentFixtureDispatch.py`. The deployed guard has no fixture allowance.
Fresh measurements that distinguish rebuilt tangent-chain geometry remain
outstanding.
