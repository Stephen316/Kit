# Sheet base thickness side

## Expectation

The shared XY base flange starts at Z = 0 and thickens toward +Z. The tab, cross-break and flattened recipes keep a 1 mm sheet above XY. The edge flange, fold, jog and sketched bend also keep their fixed sheet above XY.

## Actual behavior

All 11 retired captures in the base-flange side class stopped during baseline authoring with a measured floor of −1 mm. The prior insertion used the inverse of the sketch-frame flip and then tried reversing the stored thickness flag. The vendor API treats [thickening direction](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~InsertSheetMetalBaseFlange2.html) and [extension direction](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IBaseFlangeFeatureData~ReverseDirection.html) as separate controls.

In the g2 evidence, batch `25b3ae4d391f8ec1` measured the 1 mm sheet-parameters and break-corner bodies at Z = [−1, 0] mm. Batch `fb91f5d8c2f2a407` measured both at Z = [0, 1] mm. Base-flange batch `79976e5b8577c96b` measured four positive-side thicknesses between 1.1534 and 1.4208 mm. The measurements support keeping the checker expectations.

## Workaround

Set `ThickenDir` from the measured sketch-frame flip and leave extrusion reversal off at insertion. If the solid still extends below XY, use the native feature definition and rebuild, measuring the body after each correction. Before authoring a downstream feature, require a zero floor and the requested physical thickness, including after any thickness ownership correction.

The full capture library compiled with Framework C# 5 and the installed SOLIDWORKS interop. Live capture is still needed to verify the revised direction sequence and the downstream recipe checks.
