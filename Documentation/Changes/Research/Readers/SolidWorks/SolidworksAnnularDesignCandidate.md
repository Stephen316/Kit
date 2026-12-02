# SOLIDWORKS annular design candidate

The D19 research tool binds two typed circle contours and their radius
parameters, the shared fixed center, and the blind extrusion into a public
SDK design document. It preserves the original public full and design JSON,
stable record IDs, typed source owners, and unresolved fields.

Run `python -B re/solidworks/records/BuildAnnularDesignCandidate.py --reader <exact-PR-121-checkout> --output <new-private-directory>`.
The original and candidate JSON reopen and validate through the public SDK.
D20's two circles with distinct centers and both single-circle controls are
excluded. Native export refuses the candidate before writing any file or stream.
[Evidence, commands, and output contents](../../../../../re/solidworks/records/AnnularDesignCandidate.md)
