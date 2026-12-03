# Byte-aligned color controls for span preparation

The two [neutral control inputs](Plan.json) use distinct displacement,
literal distances, density, physical name and appearance. Both are fully
opaque. The portable color values are the binary64 results of dividing
each native byte by 255. Autodesk Fusion's setter accepts integer color
and opacity channels from 0 to 255. [Autodesk Color.setColor reference](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_Color_setColor.htm)

The older amber and teal models retain their original bytes and hashes.
Their quarter-step RGB fractions cannot be recovered exactly by dividing
integer bytes by 255. The new controls use different geometry and
materials, and do not replace those earlier observations.

`Freeze.py` constructs neutral `CadDocument` records only. It reloads
their exact JSON and runs the public preparation path's neutral admission
check. It compares all four owned expressions and verifies the portable
material fields survive admission. [The result](IntakeModels.json)
binds both neutral files, the SDK revision and the older model hashes.
The [analytic values](Golden.json) retain the original layout, each
independent driver edit and the exact restore requirements.

Use the same original independent control sequence after the exact
candidate archive is separately prepared and pinned. Each control needs
the same independently authored cylinder, effective physical name,
density, and appearance byte values. Probe one owned distance at a
time, restore the original expression and value, and save and reopen the
edited and restored archives in fresh processes. This packet contains
only neutral models and expected observations. The byte comparison is
an offline check of representation, and native color behavior remains
unmeasured here.

```text
python -B re/Fusion/SwarmSpanNativeAudit/SpanPreparation/ByteColor/Freeze.py --sdk PinnedSdk --sdk-revision EXACT_COMMIT --previous PreviousAmberTealPacket --output UnusedDirectory
```

The subsequent [candidate receipt](PublicCandidateReceipt.json) pins the two
new native archives to the SDK revision that verifies result-body
correspondence. Both strict offline reads matched the body-material link,
all four expressions, the exact RGBA values, and the raw cap locations in
live history and the saved solid. That revision also reread the unchanged
amber and teal packet. All native measurements for the byte-aligned candidates
are pending.
