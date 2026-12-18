# Native blind extrusion depth names

The SOLIDWORKS P03 research authoring case accepts `native_depth_name: true` in
its options. The collector leaves the boss depth dimension's native name intact,
locates the unique dimension on the boss for depth edits and verifies the owner
and value on native readback. The ordinary P03 case still renames that dimension
to `depth_mm`. This option does not assert what name a vendor version will choose
or qualify a decoder mapping.

Offline verification prepared distinct default and opt-in P03 cases and compiled
the configured collector for both cases without starting SOLIDWORKS. No native
capture or working-file acceptance was performed for this change.
