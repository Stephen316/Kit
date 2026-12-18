# Native revolve axis identity receipt

Catalogue program measurement now adds `selected_axis` to each revolve
operation. While selection access is active, the collector obtains the selected
axis and uses native `IsSame` comparisons to identify its owning sketch and
unique segment. A measured receipt records the sketch name, segment ID, segment
type, construction flag and axis selection type. Missing access, unsupported or
ambiguous axes, query errors and release failures produce a held receipt.
Existing operation fields are unchanged.

The training-only revolve construction learner compares a measured receipt to
the native sketch's unique construction segment and the working-reader line
already compared with that segment's coordinates. The source archive,
checkpoint and build are bound by the existing retained preflight. A missing or
held receipt remains `not_established`; a malformed or contradictory measured
receipt stops learning. Matching observations are source-specific and do not
promote a later source-only projection's axis link.

Offline verification compiled the complete catalogue sources against the
installed interop assembly without launching SOLIDWORKS. Existing retained
revolve samples held because they predate this field. Simulated additive
receipts for both revolve recipes exercised a matching segment and rejection of
a contradictory segment ID. The full retained construction learner still
completed with its axis link unestablished. No new native capture or
independent validation was performed.
