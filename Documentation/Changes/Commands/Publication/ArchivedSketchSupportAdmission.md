# Qualify archived SOLIDWORKS sketch support during SDK conversion

The SDK reopens retained SOLIDWORKS part bytes when a rectangle sketch
reports a typed archive reference. It checks the source digest and selected
configuration, then compares the sketch identity and reference with the
complete bound principal plane and frame decoded from that archive.
It does not open the path stored in source provenance.

The P03 process regression exercises public SDK conversion and explicit
document writing to an occupied Fusion destination. Both reach the existing
part text property refusal after qualifying the support reference. Wrong
plane and frame claims, missing retained bytes, and an unknown native
reference with freshly calculated digests still fail the support check.
The ordinary CLI continues to refuse the native-only feature history.
The occupied destination and its neighboring file survive every refusal.

This check covers typed rectangle support in a single active configuration.
Destination writer admission and native acceptance remain separate gates.

[SDK conversion guide](../../../Tasks/ConvertDocument.md) ·
[Public process tests](../../../../tests/Convert/Api/SupportOwner/SupportOwnerTests.py)
