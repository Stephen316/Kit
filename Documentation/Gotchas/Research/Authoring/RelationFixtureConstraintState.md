# Relation fixtures can remain underdefined

The existing standalone sketch closure requires a fully constrained sketch.
A written relation fixture often constrains only one relationship and deliberately leaves other degrees of freedom.
Reusing that closure would reject a valid relation fixture or require additional constraints absent from its written intent.

The relation builder closes its own sketches and retains their actual constraint status.
The verifier accepts native underconstrained or fully constrained solutions only.
It rejects unknown, overconstrained, invalid, unsolved and autosolve-disabled states.
It also requires no dangling, overdefining or broken relations, the requested native relation and the expected solved geometry.
This preserves the existing fully defined requirement for other standalone sketch recipes.

The installed compiler also rejected `IFace2.GetVertices` because that method is unavailable.
Collect face vertices through each edge's start and end vertices instead.
The normal-relation verifier checks all four expected top-face corners and rejects other face geometry.

[Constraint status API](https://help.solidworks.com/2025/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swConstrainedStatus_e.html)
[Relation capture change](../../../Changes/Research/Builders/SolidWorksRelationCapture.md)
Native solver and reopen behavior remain unmeasured; the offline compiler observation establishes API availability only.
