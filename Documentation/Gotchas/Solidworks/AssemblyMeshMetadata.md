# Embedded assembly mesh counts survive filtering

Expectation: an assembly with no returned meshes reports assembly_mesh_count as zero. Actual behavior: recursive embedded-document filtering cleared mesh collections and definition references but preserved the original positive count.

Reset an existing count in the shared metadata filter when tessellation is excluded, including nested assemblies. Preserve the source document and the default tessellation path. The public SDK archive-reader cases cover both direct and linked embedded assemblies; execution on the repaired revision remains pending in the native queue suite. [Review evidence](https://github.com/TryUniCAD/Kit/pull/404#discussion_r4747316322).
