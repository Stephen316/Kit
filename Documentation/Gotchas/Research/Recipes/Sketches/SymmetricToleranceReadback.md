# Symmetric sketch tolerance exposes one magnitude

The catalogue checker expected two valid native bounds for a symmetric tolerance.
The installed interop enum identifies type 4 as symmetric, status 0 as valid, and status 1 as invalid for the selected type.
SOLIDWORKS documents symmetric tolerance with one maximum variation. The two saved records returned a valid maximum of 0.1 mm and an inapplicable minimum.
The dimension also reported the line's two endpoint IDs as its attachments.

Verify the symmetric type, the single positive magnitude, and the line identity through either the segment or both endpoint IDs.
The complete offline checker accepted both saved records after this change.

[Tolerance configuration syntax](https://help.solidworks.com/2024/english/SolidWorks/sldworks/r_Tolerances_in_Configurations.htm)
