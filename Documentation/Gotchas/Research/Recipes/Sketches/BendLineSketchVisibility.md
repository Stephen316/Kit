# Bend-line sketch visibility

A bend line can exist in a flat-pattern sketch while the sketch is hidden. The [native feature visibility property](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~Visible.html) distinguishes its shown and hidden states. The qualification builder explicitly unblanks the bend-line sketch and checks its reopened visibility for the written bend-lines case. Native visibility persistence still requires controlled capture verification.
