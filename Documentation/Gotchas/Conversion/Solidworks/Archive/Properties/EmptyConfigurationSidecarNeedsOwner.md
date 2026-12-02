# Empty configuration sidecars still require a saved owner

A native SOLIDWORKS part can save a present, empty configuration property bag
while the file-wide property owner remains outside the public write profile.
Its XML path alone does not establish a configured scope. An absent path can
also mean the source never saved a bag.

Bind the XML member to the active native configuration ID and name in the
saved configuration directory, the public configuration, and the typed
ModelHeader before projecting a present empty owner. Retain the file-wide
property diagnostic separately.

[SDK behavior and contrasts](../../../../../Changes/Solidworks/Inspection/Properties/SolidworksEmptyConfigurationPropertyOwner.md)
