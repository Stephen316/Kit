# Saved writer facade exports must stay deferred

Importing the public saved-part codec directly from the SOLIDWORKS facade eagerly loaded `Core.Writing` during an ordinary reader import. Once its XML parser became a declared runtime requirement, repairing dependency installation exposed the existing deferred-import assertion rather than satisfying it.

Keep the public name in discovery and static typing, but resolve and cache it through the repository's existing lazy export mechanism when requested. Preserve the fresh isolated process checks for both unloaded writer modules and identity with the directly imported public function. See the [candidate compatibility repair](../../../../../Changes/Ci/Testing/SavedPartCandidateCompatibility.md).

Wildcard imports also expose child modules attached by Python's import machinery. An export list derived only from source declarations misses those names. Compare the actual fresh-process baseline namespace and preserve its implicit child-module exports when making the saved writer lazy.
