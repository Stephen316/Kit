# Standby startup stream location

A capture phase may be expected to start its native process in the phase directory. With standby enabled, the process starts before a phase is assigned, so its bounded startup streams first belong to the standby startup directory.

The assigned phase records the original stream paths and copies completed streams into its own directory after owned cleanup. If a drainer is still active, the phase records the incomplete state and original path instead of presenting a partial copy as complete. Retain the standby and phase directories together when investigating a startup failure.

This describes the research consolidation in [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Native execution and the combined integration are not yet qualified.
