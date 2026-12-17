# Native document reopen citations

`ISldWorks.OpenDoc6` is already used in
[`SolidWorksCapture.cs`](../../../SolidWorksAuthoring/SolidWorksCapture.cs).
Its document type argument uses `swDocumentTypes_e`: part = 1, assembly = 2,
drawing = 3. See the [document type enumeration](https://help.solidworks.com/2026/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swDocumentTypes_e.html)
and [`OpenDoc6`](https://help.solidworks.com/2026/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISldWorks~OpenDoc6.html).

This is reopen plumbing only, not evidence of assembly or drawing authoring.

For an edited drawing, [ReplaceViewModel](https://help.solidworks.com/2025/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IDrawingDoc~ReplaceViewModel.html)
takes the replacement path, drawing views and model instances. The demonstrator
requires each root component and checks all three referenced paths before
and after replacement. Native behavior has not been measured.
