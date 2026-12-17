# Full-round fillet face sets

A caller might treat a full-round fillet as an ordinary two-face fillet. The [native fillet interface documentation](https://help.solidworks.com/2024/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISimpleFilletFeatureData2.html) specifies two side-face sets and a separate centre-face set, selected with marks 2, 4 and 512 respectively.

Bind and verify all three actual seed-owned face sets after reopening. Matching a half-cylinder result or a volume alone does not establish the requested source face ownership.
