# SOLIDWORKS preflight warning triage

This inventory groups the 228-warning baseline by diagnostic class and API member.
A pending verdict means the entire member group still needs call-site review; coordinate
parameters listed as reviewed have documented geometry-dependent values. Counts refer to
the baseline, not the current scan. This is offline inspection, not native acceptance.

| Class | Member | Warnings | Parameters | Verdict |
| --- | --- | ---: | --- | --- |
| argument-count | `CreateInstance` | 2 | `?` | Framework `Activator.CreateInstance`, not the vendor member; unresolved receiver warning remains |
| argument-count | `Move` | 3 | `?` | Framework `File.Move`, not the vendor member; unresolved receiver warning remains |
| argument-count | `Split` | 4 | `?` | Framework string `Split`, not the vendor member; declared string receivers are now resolved |
| example-literal | `Add2` | 1 | `Solve` | Pending call-site review |
| example-literal | `AddConfiguration` | 4 | `AlternateName`, `Comment`, `Description`, `Options` | Pending call-site review |
| example-literal | `AddMate5` | 1 | `MateTypeFromEnum` | Value 1 is the documented concentric mate, matching the cylindrical-face fixture |
| example-literal | `AddOrdinateDimension` | 2 | `LocX`, `LocY` | Geometry coordinates LocX, LocY reviewed; no example warning needed |
| example-literal | `Create3PointArc` | 6 | `X1`, `X2`, `X3`, `Y1`, `Y2`, `Y3` | Geometry coordinates X1, X2, X3, Y1, Y2, Y3 reviewed; no example warning needed |
| example-literal | `CreateCenterLine` | 4 | `X1`, `Y1` | Geometry coordinates X1, Y1 reviewed; no example warning needed |
| example-literal | `CreateCircularSketchStepAndRepeat` | 5 | `AngleDim`, `ArcRadius`, `CreateNumOfInstancesDim`, `PatternNum`, `RadiusDim` | Pending call-site review |
| example-literal | `CreateLinearSketchStepAndRepeat` | 8 | `AngleX`, `AngleY`, `CreateNumOfInstancesDimInXDir`, `CreateNumOfInstancesDimInYDir`, `NumX`, `NumY`, `SpacingY`, `YSpacingDim` | Pending call-site review |
| example-literal | `CreatePoint` | 4 | `X`, `Y` | Geometry coordinates X, Y reviewed; no example warning needed |
| example-literal | `CreatePolygon` | 3 | `XC`, `YC`, `Yp` | Pending call-site review |
| example-literal | `EqualSegment` | 1 | `SketchType` | SketchType 2 requests sketch segments; valid domain is 1 or 2 |
| example-literal | `Evaluate2` | 1 | `NumberOfDerivatives` | Pending call-site review |
| example-literal | `FeatureBossThicken` | 1 | `Merge` | Pending call-site review |
| example-literal | `FeatureByName` | 2 | `Name` | Pending call-site review |
| example-literal | `FeatureCut4` | 7 | `AssemblyFeatureScope`, `AutoSelectComponents`, `D2`, `Dang1`, `Dang2`, `NormalCut`, `OptimizeGeometry` | Pending call-site review |
| example-literal | `FeatureExtruRefSurface3` | 4 | `D2`, `Dang1`, `Dchk1`, `Sd` | Pending call-site review |
| example-literal | `FeatureExtrusion3` | 9 | `D1`, `D2`, `Dang1`, `Dang2`, `Merge`, `T0`, `T1` | Pending call-site review |
| example-literal | `FeatureLinearPattern5` | 6 | `FromCentroid1`, `FromCentroid2`, `GeometryPattern`, `Num2`, `Spacing1`, `Spacing2` | Pending call-site review |
| example-literal | `FeatureRevolve2` | 5 | `Merge`, `OffsetDistance1`, `OffsetDistance2` | Pending call-site review |
| example-literal | `FullyDefineSketch` | 2 | `EntitiesToFullyDefine`, `UseRelations` | Pending call-site review |
| example-literal | `GetCurvesCount` | 3 | `Direction` | Pending call-site review |
| example-literal | `GetDimension2` | 1 | `Index` | Pending call-site review |
| example-literal | `GetSelectedObjectCount2` | 1 | `Mark` | Pending call-site review |
| example-literal | `GetUserPreferenceInteger` | 4 | `UserPref` | Pending call-site review |
| example-literal | `GetUserPreferenceToggle` | 2 | `UserPreferenceToggle` | Pending call-site review |
| example-literal | `InsertCrossBreak` | 1 | `Radius` | Pending call-site review |
| example-literal | `InsertCurveFilePoint` | 5 | `X`, `Y`, `Z` | Geometry coordinates X, Y, Z reviewed; no example warning needed |
| example-literal | `InsertCutSwept5` | 5 | `Alignment`, `AssemblyFeatureScope`, `AutoSelectComponents`, `BMergeSmoothFaces`, `UseFeatScope` | Pending call-site review |
| example-literal | `InsertFillSurface2` | 1 | `Options` | Pending call-site review |
| example-literal | `InsertHelix` | 2 | `Height`, `Startangle` | Pending call-site review |
| example-literal | `InsertMoveCopyBody2` | 6 | `BCopy`, `TransX`, `TransY`, `TransZ` | Pending call-site review |
| example-literal | `InsertNetBlend2` | 14 | `CreateSolid`, `EndThickness`, `FeatureScope`, `FilletRadius`, `ForceNonRational`, `MergeBody`, `NCurvesDir2`, `TessTolFactor`, `Thickness1`, `Thickness2`, `ThinSolidType`, `WantsSolid` | Pending call-site review |
| example-literal | `InsertProtrusionBlend2` | 10 | `EndTangentDir`, `KeepTangency`, `Merge`, `StartTangentDir`, `UseFeatScope` | Pending call-site review |
| example-literal | `InsertProtrusionSwept4` | 3 | `BMergeSmoothFaces`, `Merge`, `UseFeatScope` | Pending call-site review |
| example-literal | `InsertRefPlane` | 2 | `FirstConstraintAngleOrDistance` | Pending call-site review |
| example-literal | `InsertSheetMetalBaseFlange2` | 22 | `DirToUse`, `ExtrudeDist1`, `ExtrudeDist2`, `Merge`, `Radius`, `ReliefDepth`, `ReliefRatio`, `ReliefType`, `ReliefWidth`, `Thickness`, `UseAutoSelect`, `UseDefaultRelief`, `UseFeatScope`, `UseReliefRatio` | Pending call-site review |
| example-literal | `InsertSweepSurface3` | 2 | `BMergeSmoothFaces`, `UseFeatScope` | Pending call-site review |
| example-literal | `MoveOrCopy` | 2 | `KeepRelations` | Pending call-site review |
| example-literal | `PostSplitBody2` | 1 | `ConsumeCut` | Pending call-site review |
| example-literal | `ReplaceComponents2` | 1 | `ReplaceAllInstance` | Pending call-site review |
| example-literal | `RotateOrCopy` | 3 | `BaseX`, `BaseY`, `NumCopies` | Pending call-site review |
| example-literal | `ScaleOrCopy` | 3 | `BaseY`, `Copy`, `NumCopies` | Pending call-site review |
| example-literal | `Select2` | 4 | `Mark` | Pending call-site review |
| example-literal | `SelectByID2` | 28 | `Mark`, `Name`, `Type`, `X`, `Y` | Geometry coordinates X, Y reviewed; remaining parameters pending |
| example-literal | `SelectByRay` | 2 | `Append` | Pending call-site review |
| example-literal | `SetDynamicMirror` | 2 | `DynamicMirror` | Pending call-site review |
| example-literal | `SetUserPreferenceInteger` | 1 | `UserPref` | Pending call-site review |
| example-literal | `SetUserPreferenceToggle` | 4 | `UserPreferenceValue` | Pending call-site review |
| example-literal | `SimpleHole2` | 1 | `D2` | Pending call-site review |
| example-literal | `SketchAddConstraints` | 4 | `IdStr` | Pending call-site review |
| example-literal | `SketchUseEdge3` | 1 | `InnerLoops` | Pending call-site review |
| example-literal | `SplitOpenSegment` | 2 | `X`, `Y` | Geometry coordinates X, Y reviewed; no example warning needed |
