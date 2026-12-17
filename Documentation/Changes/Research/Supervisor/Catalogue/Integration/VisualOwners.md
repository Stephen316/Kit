# Historical mate ownership

SW-AUTO-PIPELINE extends #698. Run the existing assembly dependency scan
with paired part reads. Dependencies.json now includes visual_owners with
stream hash, name offsets, feature ids and occurrence ids. For held assemblies
visual_path_mates lists additional constraints backed throughout by paired
components. Original paths and direct counts are unchanged.

The research reader recognizes a bounded VisualStates record signature with
a little-endian feature id preceding the 0x800b string object and short
Unicode name. It requires the complete feature multiset, at least two matching
names and a unique root association. Unsupported layouts yield no aliases.
[Collisions](../../../../../Gotchas/Research/Offline/VisualOwnerCollisions.md)
and nested references are excluded. This does not prove geometry or solve mates.

[Replay](../../../../../../re/automation/Acceptance/AssemblyCoverage/VisualOwners.json)
added 40 to 425 direct V8 mates. Sixteen lack paired components and eight
lack decoded entities. Exit 3 preserves the source hold. Masking every third
distinct referenced root occurrence in sorted id order and clearing its path
produced 431 matching references across three assemblies without a mismatch.
The V8 informed development. These are reconstruction checks on retained data,
not independent native qualification.
