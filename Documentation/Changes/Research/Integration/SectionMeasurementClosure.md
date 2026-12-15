# Section measurement and capture compile closure

The standalone configured SOLIDWORKS capture now compiles the shared catalogue program and owner sources required by its partial capture class. Both standalone and paired capture reject null, empty, short or unsuccessful section results with a bounded diagnostic before reading their values. Successful section arrays are returned unchanged.

The [SOLIDWORKS API contract](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IModelDocExtension~GetSectionProperties2.html?format=P&value=) defines the first value as a discrete status: zero succeeds and values one through three report failure. The exact zero check is retained. Non-array returns and nonfinite area or centroid values are rejected as malformed; finite successful values remain unchanged.

Independent Windows PowerShell processes compiled each actual source set against the installed interop assembly and exercised null, empty, failed and valid section results through the compiled methods. No CAD application was launched. Existing source-bound native measurements remain historical; fresh native acceptance and hosted checks are separate requirements. See the [failure and workaround](../../../Gotchas/Research/Authoring/SectionMeasurementAndCompileClosure.md).
