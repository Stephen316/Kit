# Fusion save can split shared appearance references

Both pinned endpoint models originally used one typed appearance asset
through their body and their physical material. After native Fusion
2706.1.17 export, each of eight saved files linked the body and material
to separate typed instances with the same endpoint color. The native
runtime returned one appearance ID for both on fresh reopen. The strict
neutral graph retained the changed body material ID and matching record,
while the typed read could distinguish both references.

Compare original and saved typed reference topology as well as native
and neutral projections. Equal endpoint values and runtime IDs do not
establish persisted identity across a save.

[Both independently controlled native lifecycles](../../../Changes/Fusion/Adapter/NativeEvidence/FusionPublicEndpointPaletteLifecycle.md)
