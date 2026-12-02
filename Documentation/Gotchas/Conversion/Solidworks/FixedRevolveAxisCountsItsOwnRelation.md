# Fixed revolve axis counts its own relation

An ordinary selected construction line can have zero constraint
references. The P05 line has one. The tied unary type-17 relation selects
that exact line, and its own stored reference count is one. The selected
line's permanent mark remains a separate identity.

Resolve the actual axis and its constraint handle together. Keep the
ordered line and the feature reversal separate. Do not reuse the
zero-reference admission rule for a fixed axis, or accept a nonzero
count without its matching owned relation.
[Typed P05 evidence](../../../../re/solidworks/records/P05TypedRevolveAxisBoundary.md)
