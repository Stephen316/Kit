# Flat configuration state

A derived flat configuration and its bent parent have distinct feature suppression states. The [native suppression API](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~SetSuppression2.html) takes an explicit configuration scope. The qualification builder unsuppresses the flat feature in the active derived configuration and the reader measures both configurations before restoring the derived one. Native state persistence still requires controlled capture verification.
