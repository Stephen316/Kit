# Retained handles need subject identity

Opaque handles protect local addresses, but a handle, kind and hop do not identify the relevant class or reveal that two attempts reached the same subject. The initial retained adapter exposed only those fields, forcing arbitrary probing.

The capability now reports a stable subject identifier derived locally from the pinned target, address kind and address. The address itself stays local. Labels and primary-class or primary-vtable-slot relationships come from the authenticated root snapshot. Unknown relationships remain unresolved. Cached operations describe what the retained store can answer without a new analyzer action. Follow results retain the same subject metadata.

The process regression checks the label, root relationship, evidence identity, cached operations and stable subject identity through follow-up results. The [revision-bound acceptance record](../../../../re/automation/Investigator/RetainedAcceptance.json) keeps this proof separate from the earlier live retained-field proof. Subject identity does not establish semantic ownership or CAD acceptance.
