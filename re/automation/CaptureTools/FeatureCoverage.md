# SOLIDWORKS part registry feature coverage

Covered means a recipe targets the type in the registry. Native qualification requires separate capture evidence.
FeatureManager overloads and selection tokens are listed separately from feature types.
Before counts the existing builders. After includes the configured insert recipes.

| Registry | Recipes | Covered | Uncovered | Not applicable |
| --- | ---: | ---: | ---: | ---: |
| Before | 168 | 64 | 100 | 105 |
| After | 173 | 69 | 95 | 105 |

## Covered

### Applied feature

- `Chamfer` — `chamfer-angle-distance`, `chamfer-distance-distance`, `chamfer-face-face`, `chamfer-offset-face`, `chamfer-vertex`
- `CombineBodies` — `combine-add`, `combine-common`, `combine-subtract`
- `CosmeticThread` — `cosmetic-thread-blind`
- `DelFace` — `delete-face`, `delete-fill-face`, `delete-patch-face`
- `DeleteBody` — `delete-body`
- `Dome` — `dome-face`
- `Draft` — `draft-neutral`
- `Fillet` — `fillet-asymmetric`, `fillet-constant`, `fillet-face`, `fillet-full-round`
- `MirrorSolid` — `mirror-body`
- `MoveCopyBody` — `copy-body`, `move-body`
- `Shell` — `shell`
- `SketchHole` — `hole-depth-qualification`, `hole-simple`, `hole-support-qualification`
- `Split` — `split-body`
- `Thicken` — `thicken`

### Miscellaneous

- `CurveInFile` — `curve-xyz`
- `Scale` — `scale-body`

### Pattern

- `CirPattern` — `pattern-circular`
- `CurvePattern` — `pattern-curve`
- `LPattern` — `pattern-linear`
- `MirrorPattern` — `pattern-mirror`
- `SketchPattern` — `pattern-sketch`
- `TablePattern` — `pattern-table`

### Reference geometry

- `BoundingBox` — `ref-bounding-box`
- `CenterOfMass` — `ref-com`
- `CoordSys` — `ref-csys`
- `RefAxis` — `ref-axis`
- `RefPlane` — `plane-angle`, `plane-coincident`, `plane-mid`, `plane-offset`, `plane-parallel`, `plane-perpendicular`, `plane-projected`, `plane-tangent`, `plane-view`, `ref-plane-three-points`

### Sheet metal

- `BreakCorner` — `sm-break-corner`
- `CrossBreak` — `sm-cross-break`
- `EdgeFlange` — `sm-edge-flange`
- `FlatPattern` — `sm-bend-lines`, `sm-flat-config`, `sm-flat-pattern`, `sm-flatten`
- `Fold` — `sm-fold`
- `Hem` — `sm-hem-open`
- `Jog` — `sm-jog`
- `SM3dBend` — `sm-sketched-bend`
- `SMBaseFlange` — `sm-base-flange`, `sm-tab`
- `SheetMetal` — `sm-parameters`
- `SolidToSheetMetal` — `sm-convert`
- `UnFold` — `sm-unfold`

### Sketch and curve

- `3DProfileFeature` — `sketch-3d`
- `3DSplineCurve` — `curve-ref-points`
- `CompositeCurve` — `curve-composite`
- `Helix` — `curve-helix`, `curve-spiral`
- `ProfileFeature` — `center-rectangle`, `centerline`, `centerpoint-arc`, `centerpoint-arc-slot`, `centerpoint-straight-slot`, `dim-angular`, `dim-arc-length`, `dim-driven`, `dim-linked`, `dim-ordinate`, `dim-radius`, `dim-tolerance`, `ellipse`, `line`, `midpoint-line`, `parabola`, `parallelogram`, `partial-ellipse`, `perimeter-circle`, `polygon`, `rel-along-axis`, `rel-coincident`, `rel-collinear`, `rel-concentric`, `rel-equal`, `rel-equal-curvature`, `rel-fixed`, `rel-horizontal`, `rel-midpoint`, `rel-normal`, `rel-parallel`, `rel-perpendicular`, `rel-pierce`, `rel-symmetric`, `rel-tangent`, `rel-vertical`, `sk-chamfer`, `sk-circular-pattern`, `sk-convert`, `sk-copy`, `sk-dynamic-mirror`, `sk-extend`, `sk-fillet`, `sk-linear-pattern`, `sk-mirror`, `sk-move`, `sk-path`, `sk-rotate`, `sk-scale`, `sk-segment`, `sk-split`, `sk-trim`, `sketch-closed`, `sketch-construction`, `sketch-multi`, `sketch-on-face`, `sketch-open`, `sketch-planar`, `sketch-point`, `spline`, `straight-slot`, `tangent-arc`, `three-point-arc`, `three-point-arc-slot`, `three-point-center-rectangle`, `three-point-corner-rectangle`
- `RefPoint` — `ref-point`
- `SketchBlockDef` — `sk-block-definition`
- `SketchBlockInst` — `sk-block-instance`

### Sketch-based feature

- `Blend` — `loft-boss`, `loft-centerline`, `loft-thin`
- `BlendCut` — `loft-cut`
- `BossThin` — `extrude-thin`
- `Emboss` — `wrap-emboss`
- `Extrusion` — `extrude-midplane`, `extrude-offset-start`, `extrude-two-direction`, `extrude-up-to`
- `NetBlend` — `boundary-boss`, `boundary-cut`, `boundary-surface`
- `RevCut` — `revolve-cut`
- `Revolution` — `revolve-midplane`, `revolve-two-direction`
- `RevolutionThin` — `revolve-thin`
- `Sweep` — `sweep-boss`, `sweep-thin`
- `SweepCut` — `sweep-cut`

### Surface

- `BlendRefSurface` — `loft-surface`
- `ExtendRefSurface` — `surface-extend`
- `ExtruRefSurface` — `extrude-surface`
- `FillRefSurface` — `surface-filled`
- `OffsetRefSurface` — `surface-offset`
- `PlanarSurface` — `surface-planar`
- `RadiateRefSurface` — `surface-radiate`
- `RevolvRefSurf` — `revolve-surface`
- `SweepRefSurface` — `sweep-surface`

### Unclassified

- `MateReference` — `ref-mate-reference`
- `MoveFace` — `move-face`, `offset-face`, `rotate-face`


## Uncovered

### Applied feature

- `AdvHoleWzd`
- `Bending`
- `BodyExplodeStep`
- `CosmeticWeldBead`
- `CreateAssemFeat`
- `Deform`
- `EdgeMerge`
- `HoleWzd`
- `Imported`
- `MacroFeature`
- `MirrorStock`
- `PrtExploder`
- `Punch`
- `ReplaceFace`
- `Round fillet corner`
- `Sculpt`
- `SplitBody`
- `Stock`
- `ThickenCut`
- `VarFillet`

### Folder

- `FtrFolder`

### Imported file

- `MBimport`

### Miscellaneous

- `Attribute`
- `GridFeature`
- `LibraryFeature`
- `Sensor`

### Mold

- `Cavity`
- `MoldCoreCavitySolids`
- `MoldPartLine`
- `MoldPartingGeom`
- `MoldShutOffSrf`
- `SideCore`
- `XformStock`

### Pattern

- `APattern`
- `DimPattern`

### Scenes, lights, and cameras

- `AmbientLight`
- `CameraFeature`
- `DirectionLight`
- `PointLight`
- `SpotLight`

### Sheet metal

- `CornerRelief`
- `CornerTrim`
- `FlattenBends`
- `FormToolInstance`
- `LoftedBend`
- `NormalCut`
- `OneBend`
- `ProcessBends`
- `Rip`
- `SMGusset`
- `SMMiteredFlange`
- `SketchBend`
- `SweptFlange`
- `TabAndSlot`
- `ToroidalBend`

### Sketch and curve

- `ImportedCurve`
- `PLine`
- `RefCurve`
- `ReferenceCurve`
- `SketchBitmap`

### Sketch-based feature

- `BaseBody`
- `Boss`
- `Cut`
- `CutThin`
- `Rib`
- `SweepThread`

### Surface

- `FlattenSurface`
- `MidRefSurface`
- `RefSurface`
- `RuledSrfFromEdge`
- `SewRefSurface`
- `SurfCut`
- `TrimRefSurface`
- `UnTrimRefSurf`

### Weldment and structure system

- `AdvStructMember`
- `EndCap`
- `Gusset`
- `StrctSysBtwPtsMbrFeat`
- `StrctSysCnrFeat`
- `StrctSysCnrGrpFeat`
- `StrctSysCnrMgmtFeat`
- `StrctSysFeat`
- `StrctSysGrpFeat`
- `StrctSysMbrFeat`
- `StrctSysPathSegMbrFeat`
- `StrctSysPtToMem`
- `StrctSysRefPlnMbrFeat`
- `StrctSysSkPtLenMbrFeat`
- `StrctSysSupPlnMbrFeat`
- `StrctSysSurfPlnMbrFeat`
- `WeldBeadFeat`
- `WeldCornerFeat`
- `WeldMemberFeat`
- `WeldmentFeature`
- `WeldmentTableFeat`


## Not-applicable

### Applied feature

- `HoleSeries` — Assembly document or component feature. This qualification registry plans part documents
- `MirrorCompFeat` — Assembly document or component feature. This qualification registry plans part documents
- `Shape` — Documented as obsolete

### Assembly

- `AsmExploder` — Assembly document or component feature. This qualification registry plans part documents
- `CompExplodeStep` — Assembly document or component feature. This qualification registry plans part documents
- `ExplodeLineProfileFeature` — Assembly document or component feature. This qualification registry plans part documents
- `InContextFeatHolder` — Assembly document or component feature. This qualification registry plans part documents
- `MagneticGroundPlane` — Assembly document or component feature. This qualification registry plans part documents
- `MateCamTangent` — Assembly document or component feature. This qualification registry plans part documents
- `MateCoincident` — Assembly document or component feature. This qualification registry plans part documents
- `MateConcentric` — Assembly document or component feature. This qualification registry plans part documents
- `MateDistanceDim` — Assembly document or component feature. This qualification registry plans part documents
- `MateGearDim` — Assembly document or component feature. This qualification registry plans part documents
- `MateHinge` — Assembly document or component feature. This qualification registry plans part documents
- `MateInPlace` — Assembly document or component feature. This qualification registry plans part documents
- `MateLimitDistanceDim` — Assembly document or component feature. This qualification registry plans part documents
- `MateLinearCoupler` — Assembly document or component feature. This qualification registry plans part documents
- `MateLock` — Assembly document or component feature. This qualification registry plans part documents
- `MateParallel` — Assembly document or component feature. This qualification registry plans part documents
- `MatePerpendicular` — Assembly document or component feature. This qualification registry plans part documents
- `MatePlanarAngleDim` — Assembly document or component feature. This qualification registry plans part documents
- `MateProfileCenter` — Assembly document or component feature. This qualification registry plans part documents
- `MateRackPinionDim` — Assembly document or component feature. This qualification registry plans part documents
- `MateScrew` — Assembly document or component feature. This qualification registry plans part documents
- `MateSlot` — Assembly document or component feature. This qualification registry plans part documents
- `MateSymmetric` — Assembly document or component feature. This qualification registry plans part documents
- `MateTangent` — Assembly document or component feature. This qualification registry plans part documents
- `MateUniversalJoint` — Assembly document or component feature. This qualification registry plans part documents
- `MateWidth` — Assembly document or component feature. This qualification registry plans part documents
- `PosGroupFolder` — Assembly document or component feature. This qualification registry plans part documents
- `Reference` — Assembly document or component feature. This qualification registry plans part documents
- `ReferencePattern` — Assembly document or component feature. This qualification registry plans part documents
- `SmartComponentFeature` — Assembly document or component feature. This qualification registry plans part documents

### Drawing

- `BendTableAchor` — Drawing document feature. This qualification registry plans part documents
- `BomFeat` — Drawing document feature. This qualification registry plans part documents
- `BomTemplate` — Drawing document feature. This qualification registry plans part documents
- `DetailCircle` — Drawing document feature. This qualification registry plans part documents
- `DrBreakoutSectionLine` — Drawing document feature. This qualification registry plans part documents
- `DrSectionLine` — Drawing document feature. This qualification registry plans part documents
- `FamilyTableFeat` — Drawing document feature. This qualification registry plans part documents
- `GeneralTableAnchor` — Drawing document feature. This qualification registry plans part documents
- `HoleTableAnchor` — Drawing document feature. This qualification registry plans part documents
- `LiveSection` — Drawing document feature. This qualification registry plans part documents
- `PunchTableAnchor` — Drawing document feature. This qualification registry plans part documents
- `RevisionTableAnchor` — Drawing document feature. This qualification registry plans part documents
- `WeldTableAnchor` — Drawing document feature. This qualification registry plans part documents
- `WeldmentTableAnchor` — Drawing document feature. This qualification registry plans part documents

### Folder

- `BlockFolder` — Documented as obsolete
- `CommentsFolder` — Container or system folder. This census counts directly authored feature targets
- `CosmeticWeldSubFolder` — Container or system folder. This census counts directly authored feature targets
- `CutListFolder` — Container or system folder. This census counts directly authored feature targets
- `FeatSolidBodyFolder` — Container or system folder. This census counts directly authored feature targets
- `FeatSurfaceBodyFolder` — Container or system folder. This census counts directly authored feature targets
- `InsertedFeatureFolder` — Container or system folder. This census counts directly authored feature targets
- `MateReferenceGroupFolder` — Container or system folder. This census counts directly authored feature targets
- `ProfileFtrFolder` — Container or system folder. This census counts directly authored feature targets
- `RefAxisFtrFolder` — Container or system folder. This census counts directly authored feature targets
- `RefPlaneFtrFolder` — Container or system folder. This census counts directly authored feature targets
- `SketchSliceFolder` — Container or system folder. This census counts directly authored feature targets
- `SolidBodyFolder` — Container or system folder. This census counts directly authored feature targets
- `SubAtomFolder` — Container or system folder. This census counts directly authored feature targets
- `SubWeldFolder` — Container or system folder. This census counts directly authored feature targets
- `SurfaceBodyFolder` — Container or system folder. This census counts directly authored feature targets
- `TemplateFlatPattern` — Container or system folder. This census counts directly authored feature targets

### Miscellaneous

- `BlockDef` — Documented as obsolete
- `ViewBodyFeature` — Documented as obsolete

### Motion and simulation

- `AEM3DContact` — Motion-study feature. This qualification registry plans part documents
- `AEMGravity` — Motion-study feature. This qualification registry plans part documents
- `AEMLinearDamper` — Motion-study feature. This qualification registry plans part documents
- `AEMLinearMotor` — Motion-study feature. This qualification registry plans part documents
- `AEMLinearSpring` — Motion-study feature. This qualification registry plans part documents
- `AEMRotationalMotor` — Motion-study feature. This qualification registry plans part documents
- `AEMTorque` — Motion-study feature. This qualification registry plans part documents
- `AEMTorsionalDamper` — Motion-study feature. This qualification registry plans part documents
- `AEMTorsionalSpring` — Motion-study feature. This qualification registry plans part documents
- `SimPlotFeature` — Motion-study feature. This qualification registry plans part documents
- `SimPlotXAxisFeature` — Motion-study feature. This qualification registry plans part documents
- `SimPlotYAxisFeature` — Motion-study feature. This qualification registry plans part documents
- `SimResultFolder` — Motion-study feature. This qualification registry plans part documents

### Pattern

- `DerivedCirPattern` — Assembly document or component feature. This qualification registry plans part documents
- `DerivedHolePattern` — Assembly document or component feature. This qualification registry plans part documents
- `DerivedLPattern` — Assembly document or component feature. This qualification registry plans part documents
- `LocalChainPattern` — Assembly document or component feature. This qualification registry plans part documents
- `LocalCirPattern` — Assembly document or component feature. This qualification registry plans part documents
- `LocalCurvePattern` — Assembly document or component feature. This qualification registry plans part documents
- `LocalLPattern` — Assembly document or component feature. This qualification registry plans part documents
- `LocalSketchPattern` — Assembly document or component feature. This qualification registry plans part documents

### Reference geometry

- `GroundPlane` — Assembly document or component feature. This qualification registry plans part documents

### Sheet metal

- `TemplateSheetMetal` — Container or system folder. This census counts directly authored feature targets

### Unclassified

- `AEMLinearForce` — Motion-study feature. This qualification registry plans part documents
- `AEMLinearMotionSpring` — Motion-study feature. This qualification registry plans part documents
- `AEMTorsionalMotionSpring` — Motion-study feature. This qualification registry plans part documents
- `AbsoluteView` — Drawing document feature. This qualification registry plans part documents
- `AuxiliaryView` — Drawing document feature. This qualification registry plans part documents
- `BeltAndChain` — Assembly document or component feature. This qualification registry plans part documents
- `CenterMark` — Drawing document feature. This qualification registry plans part documents
- `DetailView` — Drawing document feature. This qualification registry plans part documents
- `DrSheet` — Drawing document feature. This qualification registry plans part documents
- `HoleTableFeature` — Drawing document feature. This qualification registry plans part documents
- `MateController` — Assembly document or component feature. This qualification registry plans part documents
- `RelativeView` — Drawing document feature. This qualification registry plans part documents
- `RevisionTableFeature` — Drawing document feature. This qualification registry plans part documents
- `SectionAssemView` — Drawing document feature. This qualification registry plans part documents
- `SectionPartView` — Drawing document feature. This qualification registry plans part documents
- `UnfoldedView` — Drawing document feature. This qualification registry plans part documents

## API cross-reference

The [machine-readable census](FeatureCoverage.json) records feature-data interfaces, selection tokens, enum provenance, and creation member pages.
A candidate link records that the help associates an interface with the member.
The extract omits the enum pages. The census uses installed interop enum values for these sources.

| API member | Link status | Candidate feature types |
| --- | --- | --- |
| `IFeatureManager.CreateCoordinateSystem` | documented interface candidates | `CoordSys` |
| `IFeatureManager.CreateCoordinateSystemUsingNumericalValues` | documented interface candidates | `CoordSys` |
| `IFeatureManager.CreateCustomBendAllowance` | definition or options factory |  |
| `IFeatureManager.CreateDefinition` | definition or options factory |  |
| `IFeatureManager.CreateFeature` | documented interface candidates | `APattern`, `BoundingBox`, `CirPattern`, `CurvePattern`, `DerivedCirPattern`, `DerivedHolePattern`, `DerivedLPattern`, `DimPattern`, `EdgeFlange`, `Fillet`, `GroundPlane`, `LPattern`, `LibraryFeature`, `LocalChainPattern`, `LocalCirPattern`, `LocalCurvePattern`, `LocalLPattern`, `LocalSketchPattern`, `MirrorCompFeat`, `NormalCut`, `RefCurve`, `Round fillet corner`, `SM3dBend`, `SMBaseFlange`, `SMGusset`, `SketchPattern`, `SolidToSheetMetal`, `Sweep`, `SweepCut`, `SweepRefSurface`, `SweepThread`, `TablePattern` |
| `IFeatureManager.CreateFormTool` | no type link in help |  |
| `IFeatureManager.CreateFormTool2` | no type link in help |  |
| `IFeatureManager.CreateSaveBodyFeature` | documented interface candidates | `CreateAssemFeat` |
| `IFeatureManager.CreateStructuralMemberGroup` | definition or options factory |  |
| `IFeatureManager.FeatureAdvancedTableDrivenPattern` | documented interface candidates | `DimPattern` |
| `IFeatureManager.FeatureBossThicken` | documented interface candidates | `Thicken`, `ThickenCut` |
| `IFeatureManager.FeatureChainPattern` | documented interface candidates | `LocalChainPattern` |
| `IFeatureManager.FeatureCircularPattern` | no type link in help |  |
| `IFeatureManager.FeatureCircularPattern2` | documented interface candidates | `CirPattern` |
| `IFeatureManager.FeatureCircularPattern3` | documented interface candidates | `CirPattern` |
| `IFeatureManager.FeatureCircularPattern4` | documented interface candidates | `CirPattern` |
| `IFeatureManager.FeatureCircularPattern5` | documented interface candidates | `CirPattern`, `LocalCirPattern` |
| `IFeatureManager.FeatureCut` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureCut2` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureCut3` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureCut4` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureCutThicken` | documented interface candidates | `Thicken`, `ThickenCut` |
| `IFeatureManager.FeatureCutThin` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureCutThin2` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureDimensionPattern` | no type link in help |  |
| `IFeatureManager.FeatureExtruRefSurface` | no type link in help |  |
| `IFeatureManager.FeatureExtruRefSurface2` | documented interface candidates | `ExtruRefSurface` |
| `IFeatureManager.FeatureExtruRefSurface3` | documented interface candidates | `ExtruRefSurface` |
| `IFeatureManager.FeatureExtrusion` | no type link in help |  |
| `IFeatureManager.FeatureExtrusion2` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureExtrusion3` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureExtrusionThin` | no type link in help |  |
| `IFeatureManager.FeatureExtrusionThin2` | documented interface candidates | `BaseBody`, `Boss`, `BossThin`, `Cut`, `CutThin`, `Extrusion` |
| `IFeatureManager.FeatureFillPattern` | documented interface candidates | `APattern` |
| `IFeatureManager.FeatureFillet` | documented interface candidates | `Fillet`, `Round fillet corner`, `VarFillet` |
| `IFeatureManager.FeatureFillet2` | documented interface candidates | `Fillet`, `Round fillet corner`, `VarFillet` |
| `IFeatureManager.FeatureFillet3` | documented interface candidates | `Fillet`, `Round fillet corner`, `VarFillet` |
| `IFeatureManager.FeatureFolderLocation` | no type link in help |  |
| `IFeatureManager.FeatureLinearPattern` | no type link in help |  |
| `IFeatureManager.FeatureLinearPattern2` | documented interface candidates | `LPattern` |
| `IFeatureManager.FeatureLinearPattern3` | documented interface candidates | `LPattern`, `LocalLPattern` |
| `IFeatureManager.FeatureLinearPattern4` | documented interface candidates | `LPattern`, `LocalLPattern` |
| `IFeatureManager.FeatureLinearPattern5` | documented interface candidates | `LPattern`, `LocalLPattern` |
| `IFeatureManager.FeatureLocalCurveDrivenPattern` | documented interface candidates | `LocalCurvePattern` |
| `IFeatureManager.FeatureLocalSketchDrivenPattern` | documented interface candidates | `LocalSketchPattern` |
| `IFeatureManager.FeatureName` | no type link in help |  |
| `IFeatureManager.FeatureRevolve` | documented interface candidates | `RevCut`, `Revolution`, `RevolutionThin` |
| `IFeatureManager.FeatureRevolve2` | documented interface candidates | `RevCut`, `Revolution`, `RevolutionThin` |
| `IFeatureManager.FeatureRevolveCut` | documented interface candidates | `RevCut`, `Revolution`, `RevolutionThin` |
| `IFeatureManager.FeatureRevolveCut2` | documented interface candidates | `RevCut`, `Revolution`, `RevolutionThin` |
| `IFeatureManager.FeatureRevolveThin` | documented interface candidates | `RevCut`, `Revolution`, `RevolutionThin` |
| `IFeatureManager.FeatureRevolveThinCut` | documented interface candidates | `RevCut`, `Revolution`, `RevolutionThin` |
| `IFeatureManager.FeatureSketchDrivenPattern` | documented interface candidates | `SketchPattern` |
| `IFeatureManager.FeatureStatistics` | no type link in help |  |
| `IFeatureManager.InsertCenterOfMass` | no type link in help |  |
| `IFeatureManager.InsertCenterOfMassReferencePoint` | no type link in help |  |
| `IFeatureManager.InsertCombineFeature` | documented interface candidates | `CombineBodies` |
| `IFeatureManager.InsertConnectionPoint` | no type link in help |  |
| `IFeatureManager.InsertConvertToSheetMetal` | no type link in help |  |
| `IFeatureManager.InsertConvertToSheetMetal2` | no type link in help |  |
| `IFeatureManager.InsertCoordinateSystem` | documented interface candidates | `CoordSys` |
| `IFeatureManager.InsertCosmeticThread` | no type link in help |  |
| `IFeatureManager.InsertCosmeticThread2` | documented interface candidates | `CosmeticThread` |
| `IFeatureManager.InsertCosmeticThread3` | configured | `CosmeticThread` |
| `IFeatureManager.InsertCosmeticWeldBead` | no type link in help |  |
| `IFeatureManager.InsertCosmeticWeldBead2` | documented interface candidates | `CosmeticWeldBead` |
| `IFeatureManager.InsertCrossBreak` | documented interface candidates | `CrossBreak` |
| `IFeatureManager.InsertCutBlend` | documented interface candidates | `Blend`, `BlendCut` |
| `IFeatureManager.InsertCutSurface` | documented interface candidates | `SurfCut` |
| `IFeatureManager.InsertCutSwept` | no type link in help |  |
| `IFeatureManager.InsertCutSwept2` | no type link in help |  |
| `IFeatureManager.InsertCutSwept3` | documented interface candidates | `Sweep`, `SweepCut`, `SweepRefSurface` |
| `IFeatureManager.InsertCutSwept4` | documented interface candidates | `Sweep`, `SweepCut`, `SweepRefSurface` |
| `IFeatureManager.InsertCutSwept5` | documented interface candidates | `Sweep`, `SweepCut`, `SweepRefSurface` |
| `IFeatureManager.InsertDeleteBody` | documented interface candidates | `DeleteBody` |
| `IFeatureManager.InsertDeleteBody2` | documented interface candidates | `DeleteBody` |
| `IFeatureManager.InsertDeleteHoleForSurface` | no type link in help |  |
| `IFeatureManager.InsertDerivedPattern` | documented interface candidates | `DerivedCirPattern`, `DerivedHolePattern`, `DerivedLPattern` |
| `IFeatureManager.InsertDerivedPattern2` | documented interface candidates | `DerivedCirPattern`, `DerivedHolePattern`, `DerivedLPattern` |
| `IFeatureManager.InsertDwgOrDxfFile` | no type link in help |  |
| `IFeatureManager.InsertDwgOrDxfFile2` | no type link in help |  |
| `IFeatureManager.InsertEdgeMerge` | no type link in help |  |
| `IFeatureManager.InsertEndCapFeature` | no type link in help |  |
| `IFeatureManager.InsertEndCapFeature2` | documented interface candidates | `EndCap` |
| `IFeatureManager.InsertEndCapFeature3` | documented interface candidates | `EndCap` |
| `IFeatureManager.InsertFeatureChamfer` | documented interface candidates | `Chamfer` |
| `IFeatureManager.InsertFeatureLock` | no type link in help |  |
| `IFeatureManager.InsertFeatureTreeFolder` | no type link in help |  |
| `IFeatureManager.InsertFeatureTreeFolder2` | no type link in help |  |
| `IFeatureManager.InsertFillSurface` | no type link in help |  |
| `IFeatureManager.InsertFillSurface2` | documented interface candidates | `FillRefSurface` |
| `IFeatureManager.InsertFilletBeadFeature` | documented interface candidates | `WeldBeadFeat` |
| `IFeatureManager.InsertFilletBeadFeature2` | documented interface candidates | `EndCap`, `Gusset`, `WeldBeadFeat`, `WeldMemberFeat`, `WeldmentFeature` |
| `IFeatureManager.InsertFilletBeadFeature3` | documented interface candidates | `WeldBeadFeat` |
| `IFeatureManager.InsertFlattenSurface` | documented interface candidates | `FlattenSurface` |
| `IFeatureManager.InsertFlattenSurface2` | documented interface candidates | `FlattenSurface` |
| `IFeatureManager.InsertFlexFeature` | no type link in help |  |
| `IFeatureManager.InsertFormToolFeature` | no type link in help |  |
| `IFeatureManager.InsertFreeform` | no type link in help |  |
| `IFeatureManager.InsertFreeform2` | no type link in help |  |
| `IFeatureManager.InsertGlobalBoundingBox` | documented interface candidates | `BoundingBox` |
| `IFeatureManager.InsertGlobalBoundingBox2` | documented interface candidates | `BoundingBox` |
| `IFeatureManager.InsertGridFeature` | no type link in help |  |
| `IFeatureManager.InsertGroundPlane` | documented interface candidates | `GroundPlane` |
| `IFeatureManager.InsertGussetFeature` | documented interface candidates | `Gusset` |
| `IFeatureManager.InsertGussetFeature2` | documented interface candidates | `Gusset` |
| `IFeatureManager.InsertGussetFeature3` | documented interface candidates | `Gusset` |
| `IFeatureManager.InsertIndent` | documented interface candidates | `Punch` |
| `IFeatureManager.InsertLiveSectionPlane` | no type link in help |  |
| `IFeatureManager.InsertMacroFeature` | no type link in help |  |
| `IFeatureManager.InsertMacroFeature2` | no type link in help |  |
| `IFeatureManager.InsertMacroFeature3` | documented interface candidates | `MacroFeature` |
| `IFeatureManager.InsertMateReference` | no type link in help |  |
| `IFeatureManager.InsertMateReference2` | no type link in help |  |
| `IFeatureManager.InsertMidSurface` | no type link in help |  |
| `IFeatureManager.InsertMirrorFeature` | documented interface candidates | `MirrorPattern`, `MirrorSolid` |
| `IFeatureManager.InsertMirrorFeature2` | documented interface candidates | `MirrorPattern`, `MirrorSolid` |
| `IFeatureManager.InsertMoldCoreCavitySolids` | documented interface candidates | `Cavity`, `SideCore` |
| `IFeatureManager.InsertMoldPartingLine` | documented interface candidates | `MoldPartLine` |
| `IFeatureManager.InsertMoldPartingSurface` | documented interface candidates | `MoldPartingGeom` |
| `IFeatureManager.InsertMoldShutOffSurface` | documented interface candidates | `MoldShutOffSrf` |
| `IFeatureManager.InsertMoveCopyBody` | no type link in help |  |
| `IFeatureManager.InsertMoveCopyBody2` | documented interface candidates | `MoveCopyBody` |
| `IFeatureManager.InsertMoveFace` | no type link in help |  |
| `IFeatureManager.InsertMoveFace2` | no type link in help |  |
| `IFeatureManager.InsertMoveFace3` | no type link in help |  |
| `IFeatureManager.InsertMultiFaceDraft` | documented interface candidates | `Draft` |
| `IFeatureManager.InsertNetBlend` | documented interface candidates | `NetBlend` |
| `IFeatureManager.InsertNetBlend2` | documented interface candidates | `NetBlend` |
| `IFeatureManager.InsertProtrusionBlend` | documented interface candidates | `Blend`, `BlendCut` |
| `IFeatureManager.InsertProtrusionBlend2` | documented interface candidates | `Blend`, `BlendCut` |
| `IFeatureManager.InsertProtrusionSwept` | no type link in help |  |
| `IFeatureManager.InsertProtrusionSwept2` | no type link in help |  |
| `IFeatureManager.InsertProtrusionSwept3` | documented interface candidates | `Sweep`, `SweepCut`, `SweepRefSurface` |
| `IFeatureManager.InsertProtrusionSwept4` | documented interface candidates | `Sweep`, `SweepCut`, `SweepRefSurface` |
| `IFeatureManager.InsertRefPlane` | documented interface candidates | `RefPlane` |
| `IFeatureManager.InsertReferencePoint` | documented interface candidates | `RefPoint` |
| `IFeatureManager.InsertRevolvedRefSurface` | documented interface candidates | `RevCut`, `Revolution`, `RevolutionThin`, `RevolvRefSurf` |
| `IFeatureManager.InsertRib` | documented interface candidates | `Rib` |
| `IFeatureManager.InsertRuledSurfaceFromEdge` | no type link in help |  |
| `IFeatureManager.InsertRuledSurfaceFromEdge2` | documented interface candidates | `RuledSrfFromEdge` |
| `IFeatureManager.InsertSaveOutBodies` | no type link in help |  |
| `IFeatureManager.InsertScale` | documented interface candidates | `Scale` |
| `IFeatureManager.InsertSecurityNote` | documented interface candidates | `MacroFeature` |
| `IFeatureManager.InsertSewRefSurface` | documented interface candidates | `SewRefSurface` |
| `IFeatureManager.InsertSheetMetal3dBend` | documented interface candidates | `FlattenBends`, `ProcessBends`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalBaseFlange` | documented interface candidates | `SMBaseFlange`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalBaseFlange2` | documented interface candidates | `SMBaseFlange`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalCornerTrim` | documented interface candidates | `BreakCorner`, `CornerTrim`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalEdgeFlange` | no type link in help |  |
| `IFeatureManager.InsertSheetMetalEdgeFlange2` | documented interface candidates | `EdgeFlange`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalGussetFeature` | documented interface candidates | `SMGusset` |
| `IFeatureManager.InsertSheetMetalGussetFeature2` | documented interface candidates | `SMGusset` |
| `IFeatureManager.InsertSheetMetalGussetFeature3` | documented interface candidates | `SMGusset` |
| `IFeatureManager.InsertSheetMetalHem` | documented interface candidates | `Hem`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalHem2` | configured | `Hem`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalLoftedBend` | documented interface candidates | `Blend`, `BlendCut`, `LoftedBend`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalLoftedBend2` | documented interface candidates | `Blend`, `BlendCut`, `LoftedBend`, `SheetMetal` |
| `IFeatureManager.InsertSheetMetalMiterFlange` | documented interface candidates | `SMMiteredFlange`, `SheetMetal` |
| `IFeatureManager.InsertSlicing` | no type link in help |  |
| `IFeatureManager.InsertSplitLineIntersect` | documented interface candidates | `PLine` |
| `IFeatureManager.InsertStructuralWeldment` | no type link in help |  |
| `IFeatureManager.InsertStructuralWeldment2` | documented interface candidates | `WeldMemberFeat`, `WeldmentFeature` |
| `IFeatureManager.InsertStructuralWeldment3` | documented interface candidates | `WeldMemberFeat`, `WeldmentFeature` |
| `IFeatureManager.InsertStructuralWeldment4` | documented interface candidates | `WeldMemberFeat`, `WeldmentFeature` |
| `IFeatureManager.InsertStructuralWeldment5` | documented interface candidates | `WeldMemberFeat`, `WeldmentFeature` |
| `IFeatureManager.InsertSubFolder` | no type link in help |  |
| `IFeatureManager.InsertSubWeldFolder` | no type link in help |  |
| `IFeatureManager.InsertSubWeldFolder2` | no type link in help |  |
| `IFeatureManager.InsertSweepSurface` | no type link in help |  |
| `IFeatureManager.InsertSweepSurface2` | no type link in help |  |
| `IFeatureManager.InsertSweepSurface3` | documented interface candidates | `Sweep`, `SweepCut`, `SweepRefSurface` |
| `IFeatureManager.InsertTableDrivenPattern` | documented interface candidates | `TablePattern` |
| `IFeatureManager.InsertTableDrivenPattern2` | documented interface candidates | `TablePattern` |
| `IFeatureManager.InsertUntrimSurface` | documented interface candidates | `ExtendRefSurface` |
| `IFeatureManager.InsertUntrimSurface2` | documented interface candidates | `ExtendRefSurface` |
| `IFeatureManager.InsertVariablePitchHelix` | documented interface candidates | `Helix` |
| `IFeatureManager.InsertVaryInstanceIncrement` | no type link in help |  |
| `IFeatureManager.InsertVaryInstanceOverride` | no type link in help |  |
| `IFeatureManager.InsertWeldmentCutList` | no type link in help |  |
| `IFeatureManager.InsertWeldmentCutList2` | no type link in help |  |
| `IFeatureManager.InsertWeldmentFeature` | no type link in help |  |
| `IFeatureManager.InsertWeldmentTrimFeature` | documented interface candidates | `WeldCornerFeat` |
| `IFeatureManager.InsertWeldmentTrimFeature2` | documented interface candidates | `WeldCornerFeat` |
| `IFeatureManager.InsertWrapFeature` | documented interface candidates | `Emboss` |
| `IFeatureManager.InsertWrapFeature2` | configured | `Emboss` |
| `IModelDoc2.InsertDome` | configured | `Dome` |
| `IModelDoc2.InsertRadiateSurface` | configured | `RadiateRefSurface` |
