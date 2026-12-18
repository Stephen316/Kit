# Fillet tangent propagation uses a saved byte

The installed `Fillet_c` getter reads a 32-bit member at `+0x81c`.
The serializer writes an unsigned byte and widens it after reading.
The byte follows the local `f870` list, so radius edits can shift it
relative to the feature start. Bind the typed owner and list before
reading the byte.

See the [loader-backed comparison](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/Fillets/FilletTangentPropagation.md).
