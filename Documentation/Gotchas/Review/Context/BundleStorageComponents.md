# Bundle storage path components

Git source names and bundle storage names have different roles. Git sources can retain Unicode names in the immutable inventory. Bundle storage uses generated directory names, fixed metadata names and hexadecimal object identities.

Reconstruct storage components from the permitted ASCII letters, digits, period, underscore, hyphen and space within a canonical trusted root. Reject empty components, parent traversal, oversized names and unsupported characters before filesystem access. Keep the descriptor-based file checks and real-path containment checks.

The regression includes an unchanged Unicode-named source, reads its exact content through the source ID, and retains the traversal and symlink refusal checks. Trusted checkout roots can still contain Unicode; the component restriction applies to paths selected inside those roots.
