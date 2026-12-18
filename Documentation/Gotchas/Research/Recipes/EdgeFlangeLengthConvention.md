# Edge flange length convention

A flange's numeric length is ambiguous without its virtual-sharp convention. The [native enumeration](https://help.solidworks.com/2024/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swFlangeDimTypes_e.html) distinguishes outer virtual sharp, inner virtual sharp and bend tangent. The qualification builder explicitly requests the written outer-virtual-sharp mode and checks it after reopening alongside the source edge and bend geometry. Native placement remains unverified.
