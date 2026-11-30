# Changed submodule sources

A Git submodule entry records an external commit identity, not a blob containing the submodule's source. Reading the selected repository snapshots cannot supply that external source by itself.

Mark gitlink entries explicitly unavailable before reporting input completeness. Keep their revision, path, mode and commit identity in the inventory, and report incomplete input when one is required. Do not claim complete source coverage, fetch an untrusted external repository automatically, or wait for the final validator to discover that a required entry cannot be read.

The real-process regression creates added, removed and updated gitlinks with external commit IDs absent from the local object store. Native change discovery and production preparation return three unavailable changed paths and incomplete coverage without aborting preparation; complete validation remains blocked.
