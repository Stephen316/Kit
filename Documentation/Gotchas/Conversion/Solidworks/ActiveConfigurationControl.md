# Selecting an already active configuration does not verify switching

A CLI check that supplies the only active configuration can pass even when the selection option is ignored. `CircularProperties.SLDPRT` has only `modeled default`; it establishes text-property scopes rather than switching to another native state.

Keep that native scope check, and exercise option dispatch with a separate saved neutral document containing distinct active and inactive variants. Require the inactive variant to become active, the original variant to become inactive, and the input bytes to remain unchanged. Keep native multi-configuration evidence explicitly open until an independently authored native control supports that claim. The later-phase process check and [retained audit](../../../../re/solidworks/LaterPhaseCoverage.md) separate these scopes.
