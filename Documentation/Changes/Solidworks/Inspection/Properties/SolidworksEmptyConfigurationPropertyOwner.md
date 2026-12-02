# SOLIDWORKS empty configuration property owner

Strict full and design-only SOLIDWORKS reads retain
`solidworks.empty_configuration_property_owner` for the measured modern
keyed property profile. The record carries the public configuration ID, the
native configuration ID and the saved name. It requires a present empty
configuration property XML member, the same active configuration in the
saved directory and SDK projection, and a matching typed ModelHeader.

The empty configuration bag is a separately verified source observation.
The existing optional property diagnostic and write guard still apply.
Missing, malformed, nonempty or mis-scoped configured properties do not
publish an empty configuration owner.

The SDK integration covers the eight pinned native P03 controls and the
source-order generated candidate in both read modes and through the public
JSON round trip. Archive contrasts remove the sidecar, reassign it to
another owner, corrupt its XML or supply a nonempty native sidecar. Each
withholds the proof while preserving body geometry and the existing diagnostic.

[SDK and JSON verification](../../../../../tests/Convert/Solidworks/Properties/SummarySaveTests.py) · [Present empty sidecars](../../../../Gotchas/Conversion/Solidworks/Archive/Properties/EmptyConfigurationSidecarNeedsOwner.md)
