# Rebuild failure diagnostics

A failed `ForceRebuild3` reports only a Boolean, so a failed native reopen does not identify the feature or cause. The retained `surface-filled` capture rejected the baseline reopen with only the document title. Use `IModelDocExtension.GetWhatsWrong` to record the feature names, error codes, and warning flags when a rebuild fails. The API can itself fail or return no entries, so retain its status as well. Assembly and drawing documents use the documented `swRebuildAll` extension option; parts use `ForceRebuild3(false)`.

The retained capture is `Registry/g2/Captures/surface-filled/Retired/20261219T164748Z/structure.json`. A new owned native capture must establish whether the underlying feature now rebuilds and whether the diagnostic identifies its failure if it does not.
