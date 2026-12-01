# SOLIDWORKS assembly tessellation control

Set `include_tessellation=False` on `convert.open_document` to omit meshes,
component-definition mesh references and the tessellation capability from native,
embedded and linked assemblies. Existing assembly_mesh_count metadata becomes
zero. The default retains meshes. Strict component resolution still checks native
cache evidence; component instances and resolution diagnostics are preserved.

Five offline SDK/archive cases passed at `36f6ef7b1e` in 26.17 seconds on Python
3.14.6: path, bytes, linked native, embedded and linked embedded assemblies.
These verify reader filtering, valid references and unchanged resolution, not
native CAD output qualification. Metadata-count assertions were added later;
current-revision archive execution and native queue acceptance remain pending.
Formatting, typing and steering passed locally.

See [SDK options](../../../../Reference/Overview/ApiReference.md) and
[cache evidence](../../../../Gotchas/Conversion/Solidworks/Readers/AssemblyTessellationOptOut.md).
