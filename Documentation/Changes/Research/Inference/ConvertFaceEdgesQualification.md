# Convert face edges qualification

The SOLIDWORKS qualification catalogue accepts the written `sk-convert` case. It builds the pinned 40 ? 20 ? 10 mm block, starts a sketch on its top face and converts its four selected edges. Reopened readings include the sketch lines, dimensions, all relation records, defining entities, source-edge identities and support face. Independent checks require the original block, four exact perimeter lines and one unsuppressed `USEEDGE` relation per line to its corresponding original edge.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual native creation, relation resolution and reopening remain unverified; incomplete or ambiguous relations fail qualification.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. Offline synthetic receipt checks accepted the expected case and rejected altered source-edge identity, relation type, support, line and body volume.
