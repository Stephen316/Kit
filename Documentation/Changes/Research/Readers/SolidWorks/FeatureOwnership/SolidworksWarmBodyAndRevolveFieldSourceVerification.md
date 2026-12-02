# SOLIDWORKS warm body and revolve field source verification

The [exact-build research record](../../../../../../re/solidworks/records/WarmPublicBodyAndRevolveFieldSources.md)
identifies the keyed, alternate receiver, ordered cache and atom-manager
routes of the first model-level body query in SOLIDWORKS 34.4.1.1011.
Use these routes to interpret the frozen native bracket and keep the first
public body collection tied to the actual reached path.

The record also resolves the current revolve end owner, end types, single-end
behaviour and offset/reference accessors. Verification used the original
PE and read-only static analysis, then compared against pinned #121 source
controls. Warm partition ancestry, the general revolve feature `f870`
consumer and unqualified end writer holdouts remain open. SDK guards are
unchanged.
