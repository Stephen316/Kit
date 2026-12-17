# Conic rho capture binding

The written `conic` recipe requires stored rho 0.5. It is tempting to pass its visual shoulder and tangent intersection directly to a native builder and infer rho from the resulting shape. The documented [CreateConic method](https://help.solidworks.com/2024/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISketchManager~CreateConic.html) instead specifies focus, apex and endpoints, and the current capture reader has no independently verified stored-rho accessor. Geometry alone therefore does not establish the specified native control.

Keep this recipe held until a source-bound mapping and independent reopened rho measurement are established. The ellipse and parabola catalogue additions do not qualify it.
