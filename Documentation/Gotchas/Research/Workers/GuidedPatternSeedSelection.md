# Guided pattern seed selection

The SOLIDWORKS catalogue builder already selects the seed feature with mark 4
before calling `CreateDefinition`. Reassigning `PatternFeatureArray` on that
definition may look redundant, but it can fault the native server.

In batch `bfed443c193a5597` on capture-tools tree
`5cd8bac93f03e7a541f9c491eb2c108479833edd`, curve-, sketch-, and table-driven
patterns each raised `RPC_E_SERVERFAULT` from the setter. The case timing stacks
in `Casea3dd908d45daebdf`, `Case8f04db3a6d640a94`, and
`Case3fa4d929fb0cfdd3` identify the failing interfaces. This tree already used
plain object arrays.

Follow the SOLIDWORKS API feature-data initialization sequence. Select the seed
and its guide before creating the definition, set the other pattern properties,
then create the feature. Retain the native feature and geometry checks during
recapture.
