# A cylinder face pick can leave the tangent branch ambiguous

The tangent plane builder picked the cylindrical face at +X and added a parallel constraint against the Right Plane.
The four saved records put the tangent plane at x = -10 mm on a cylinder with a 10 mm radius.
Tangency and parallelism allow either side, but the written recipe requires +X.

Select the cylindrical face and request the flipped tangent solution on that reference.
The checker still requires +X incidence and the tangent and parallel reference constraints.
The old recordings still fail incidence. The flip request passed the C# 5 compilation check and awaits native verification, including readback of its constraint bit.

[Reference plane constraints](https://help.solidworks.com/2024/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swRefPlaneReferenceConstraints_e.html)
