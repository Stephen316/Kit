# Closed-profile membership in public FreeCAD writes

Public `write_document` and `convert` calls that select FreeCAD require every closed-profile member to belong to its own sketch.
The registry checks root and embedded documents before it stages a file or stream.
The error identifies the source document, sketch and invalid member.
The check also applies when the call disables document validation or permits carriers.

Use Kit interchange JSON to retain and inspect the original operand.
The command-line converter also applies its existing feature-history requirement.
This check concerns membership. Contour geometry and native application acceptance require separate evidence.
See the [FreeCAD adapter reference](../../Reference/Adapters/Freecad.md) and [ownership gotcha](../../Gotchas/Conversion/Freecad/ForeignProfileMembers.md).

## Verification

At base `304b8b6ec5914c0cfcc3aca4fcc0c88d905e6887`, both public SDK paths emitted the authored standalone sketch control with a foreign member.
The two outputs had the same SHA-256 `79658c16c860b4f501a6f356cd32a7da2452927f83dacfa2faa5bf6e649414b0`.
The archive contained two native sketch objects and stored the invalid operand in the Kit `ClosedProfilesJSON` string.
The native sketch marked the original perimeter edge as construction geometry after the foreign identity replaced that edge in the declared profile.
Both SDK results reported native editable-sketch transfer.

The regression covers a valid local member, a foreign sketch entity and a parameter used as a member.
It checks both public SDK paths, existing file and stream data, a missing output parent, and inspection JSON round trip.
For both SDK outputs, the valid control checks two native sketch objects with distinct circle centers and radii in `Document.xml`.
The command-line process controls verify its earlier history refusal for local and foreign members and preserve source and destination bytes.
All ten cases passed on Windows with Python 3.14.6 and pytest 9.1.1.
The run included the existing CLI catalogue, qualified Fusion conversion and round trip, and CLI writer policy controls.
