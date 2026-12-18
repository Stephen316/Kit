# Assembly mate endpoint measurement

The supervised catalogue assembly capture records `observations.assembly_mate_identity` separately from its existing component measurements. It inspects native mate features and their endpoint reference type, pinned component source and configuration, same-document persistent references, face and owning feature identity, and face numeric IDs when available. It records baseline, fresh reopen, rebuild, edited and restored states, and each pinned saved-file reopen. Missing or unsupported references hold; the measurement does not establish a correspondence with archive topology. A first-phase receipt from an older capture keeps its missing baseline held on resume. Existing prerequisite checks and native dispatch ownership remain in force.

The complete capture program compiled offline against the installed SOLIDWORKS interop. No native process ran and no endpoint was measured in this verification. The existing assembly recipes create components without mates, so a separately authorized mate-bearing fixture and independent comparison are still required before this can establish a face topology rule.

Native COM and explicit fixture-validation failures hold the affected identity measurement. Unexpected managed exceptions propagate to the capture owner instead of being reported as missing endpoint evidence.
