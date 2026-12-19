# Sheet thickness can remain owned by the base flange

The retired `sm-parameters` capture at
`Registry/g2/Captures/sm-parameters/Retired/1797722179288746700` retained
0.001 m of body thickness after editing the sheet feature and reported no
matching display dimensions. In batch `79976e5b8577c96b`, a base flange edit
changed both definitions and the measured body thickness. Resolve the current
configuration's driving dimension first. When no driver is exposed, edit the
owning base flange with its thickness override enabled and verify both
definitions and the body after the rebuild.

[IBaseFlangeFeatureData.Thickness API](https://help.solidworks.com/2026/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IBaseFlangeFeatureData~Thickness.html)
