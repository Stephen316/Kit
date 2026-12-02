# Derive geometry for a verified SOLIDWORKS rectangular boss

The strict SDK reader can build the neutral solid of a supported rectangular
blind boss from its saved feature history. The reader requires the verified
terminal body owner, ordered four-line profile, saved constraints, support frame
and signed blind depth. It uses the existing analytic prism builder.

The reader checks the actual archive directory for partition and ghost
partition members. Existing members or payloads keep the saved-geometry path.
Design-only reads still omit B-rep. Raw extraction does not return derived data.
[Partition presence gotcha](../../../../Gotchas/Conversion/Solidworks/Readers/EmptyPartitionIsPresent.md)

Ten focused SDK cases covered the exact 33,844-byte source-order P03 candidate
and the absence, malformed framing, unknown geometry and valid cache controls.
The derived solid has one region, six faces, twelve edges and eight vertices.
Its volume is 8,000 mm³, area is 2,800 mm², and centroid is (20, 10, 5) mm.
These values match the existing [native witness](https://github.com/TryUniCAD/Kit/pull/338).
The existing research candidate still requires separate whole-source and native
writer qualification.
