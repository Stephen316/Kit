# Reference-curve counts can outlive segment access

Retired SOLIDWORKS catalogue receipts report a positive
`IReferenceCurve.GetSegmentCount` when the object-returning accessors yield no
usable segment edges. This occurred for five reference-curve recipes, including
attempts using feature reselection and document redraw.

Probe the documented `IGetFirstSegment` and `IGetNextSegment` methods and the
feature's wire-body route. The installed API help marks `IGetSegments` as
unsupported in C# and lists no `IReferenceCurve.GetBody` member.
`ICompositeCurveFeatureData.GetEntitiesToJoin` returns the input selections.
`IHelixFeatureData` exposes helix and spiral controls, and
`ICurveDrivenPatternFeatureData.D1Direction` references the pattern's guide.
Use generated geometry to verify trim and endpoints.

[Capture adapter and verification](../../../Changes/Research/Capture/SolidworksReferenceCurveSegments.md)
