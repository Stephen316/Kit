# SOLIDWORKS part registry feature coverage

Covered means a recipe targets the type in the registry. Native qualification requires separate capture evidence.
FeatureManager overloads and selection tokens are listed separately from feature types.
Before counts the existing builders. After includes the configured insert recipes.

| Registry | Recipes | Covered | Uncovered | Not applicable |
| --- | ---: | ---: | ---: | ---: |
| Before | 179 | 65 | 124 | 81 |
| After | 202 | 80 | 109 | 81 |

## Covered

### Applied feature

- `Chamfer` — `chamfer-angle-distance`, `chamfer-distance-distance`, `chamfer-distance-study-first`, `chamfer-distance-study-second`, `chamfer-face-face`, `chamfer-offset-face`, `chamfer-vertex`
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
- `ThickenCut` — `surface-thicken-cut`

### Miscellaneous

- `CurveInFile` — `curve-xyz`
- `Scale` — `scale-body`

### Pattern

- `APattern` — `pattern-fill-perforation`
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
- `LoftedBend` — `sm-lofted-bend`
- `Rip` — `sm-rip`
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
- `PLine` — `split-line-projected`
- `ProfileFeature` — `center-rectangle`, `centerline`, `centerpoint-arc`, `centerpoint-arc-slot`, `centerpoint-straight-slot`, `centerpoint-straight-slot-width`, `dim-angular`, `dim-arc-length`, `dim-driven`, `dim-linked`, `dim-ordinate`, `dim-radius`, `dim-tolerance`, `ellipse`, `line`, `midpoint-line`, `parabola`, `parabola-focus-3`, `parabola-focus-7`, `parallelogram`, `parallelogram-width`, `partial-ellipse`, `partial-ellipse-major`, `partial-ellipse-seam`, `perimeter-circle`, `perimeter-circle-radius`, `polygon`, `rel-along-axis`, `rel-coincident`, `rel-collinear`, `rel-concentric`, `rel-equal`, `rel-equal-curvature`, `rel-fixed`, `rel-horizontal`, `rel-midpoint`, `rel-normal`, `rel-parallel`, `rel-perpendicular`, `rel-pierce`, `rel-symmetric`, `rel-tangent`, `rel-vertical`, `sk-chamfer`, `sk-circular-pattern`, `sk-convert`, `sk-copy`, `sk-dynamic-mirror`, `sk-extend`, `sk-fillet`, `sk-linear-pattern`, `sk-mirror`, `sk-move`, `sk-path`, `sk-rectangle-circles-independent`, `sk-rectangle-circles-lines`, `sk-rotate`, `sk-scale`, `sk-segment`, `sk-split`, `sk-trim`, `sketch-closed`, `sketch-construction`, `sketch-multi`, `sketch-on-face`, `sketch-open`, `sketch-planar`, `sketch-point`, `spline`, `straight-slot`, `tangent-arc`, `three-point-arc`, `three-point-arc-slot`, `three-point-center-rectangle`, `three-point-corner-rectangle`
- `RefCurve` — `curve-project-face`, `curve-project-plane-a`, `curve-project-plane-a-reverse-order-cc76c984b16a1f2f`, `curve-project-plane-b`, `curve-project-plane-b-reverse-order-fa6924bb877c55fa`, `curve-project-source-a`, `curve-project-source-a-reverse-order-e34f1285832fbe27`, `curve-project-source-b`, `curve-project-source-b-reverse-order-c00d91b4e2ef692c`
- `RefPoint` — `ref-point`
- `SketchBlockDef` — `sk-block-definition`
- `SketchBlockInst` — `sk-block-instance`

### Sketch-based feature

- `Blend` — `loft-boss`, `loft-centerline`, `loft-thin`
- `BlendCut` — `loft-cut`
- `BossThin` — `extrude-thin`
- `Emboss` — `wrap-emboss`
- `Extrusion` — `extrude-midplane`, `extrude-offset-start`, `extrude-two-direction`, `extrude-up-to`
- `NetBlend` — `boundary-boss`, `boundary-surface`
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
- `FlattenSurface` — `surface-flatten`
- `OffsetRefSurface` — `surface-offset`
- `PlanarSurface` — `surface-planar`
- `RadiateRefSurface` — `surface-radiate`
- `RevolvRefSurf` — `revolve-surface`
- `RuledSrfFromEdge` — `surface-ruled-edge`
- `SewRefSurface` — `surface-knit`
- `SurfCut` — `surface-cut`
- `SweepRefSurface` — `sweep-surface`

### Unclassified

- `MateReference` — `ref-mate-reference`
- `MoveFace` — `move-face`, `offset-face`, `rotate-face`
- `NetBlendCut` — `boundary-cut`


## Uncovered

### Applied feature

- `AdvHoleWzd`
- `Bending`
- `BodyExplodeStep`
- `CosmeticWeldBead`
- `CreateAssemFeat`
- `Deform`
- `EdgeMerge`
- `HoleSeries` — [Part document evidence](https://help.solidworks.com/2025/english/SolidWorks/sldworks/c_Hole_Series_Overview.htm)
- `HoleWzd`
- `Imported`
- `MacroFeature`
- `MirrorStock`
- `PrtExploder`
- `Punch`
- `ReplaceFace`
- `Round fillet corner`
- `Sculpt`
- `Shape`
- `SplitBody`
- `Stock`
- `VarFillet`

### Drawing

- `BomFeat` — [Part document evidence](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_creating_boms_parts_assemblies.htm)
- `LiveSection` — [Part document evidence](https://help.solidworks.com/2024/English/SolidWorks/sldworks/t_instant3d_live_section_planes.htm)

### Folder

- `BlockFolder`
- `CommentsFolder`
- `CosmeticWeldSubFolder`
- `CutListFolder`
- `FeatSolidBodyFolder`
- `FeatSurfaceBodyFolder`
- `FtrFolder`
- `InsertedFeatureFolder`
- `MateReferenceGroupFolder`
- `ProfileFtrFolder`
- `RefAxisFtrFolder`
- `RefPlaneFtrFolder`
- `SketchSliceFolder`
- `SolidBodyFolder`
- `SubAtomFolder`
- `SubWeldFolder`
- `SurfaceBodyFolder`
- `TemplateFlatPattern`

### Imported file

- `MBimport`

### Miscellaneous

- `Attribute`
- `BlockDef`
- `GridFeature`
- `LibraryFeature`
- `Sensor`
- `ViewBodyFeature`

### Mold

- `Cavity`
- `MoldCoreCavitySolids`
- `MoldPartLine`
- `MoldPartingGeom`
- `MoldShutOffSrf`
- `SideCore`
- `XformStock`

### Pattern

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
- `NormalCut`
- `OneBend`
- `ProcessBends`
- `SMGusset`
- `SMMiteredFlange`
- `SketchBend`
- `SweptFlange`
- `TabAndSlot`
- `TemplateSheetMetal`
- `ToroidalBend`

### Sketch and curve

- `ImportedCurve`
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

- `MidRefSurface`
- `RefSurface`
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

- `MirrorCompFeat` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/HIDD_DVE_HIDD_DVE_MIRROR_SUBASSEMBLY_FIRST_PAGE.htm))

### Assembly

- `AsmExploder` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `CompExplodeStep` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `ExplodeLineProfileFeature` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `InContextFeatHolder` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MagneticGroundPlane` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateCamTangent` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateCoincident` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateConcentric` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateDistanceDim` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateGearDim` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateHinge` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateInPlace` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateLimitDistanceDim` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateLinearCoupler` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateLock` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateParallel` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MatePerpendicular` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MatePlanarAngleDim` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateProfileCenter` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateRackPinionDim` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateScrew` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateSlot` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateSymmetric` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateTangent` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateUniversalJoint` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `MateWidth` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `PosGroupFolder` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `Reference` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `ReferencePattern` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `SmartComponentFeature` — Assembly feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))

### Drawing

- `BendTableAchor` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `BomTemplate` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `DetailCircle` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `DrBreakoutSectionLine` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `DrSectionLine` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `FamilyTableFeat` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `GeneralTableAnchor` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `HoleTableAnchor` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `PunchTableAnchor` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `RevisionTableAnchor` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `WeldTableAnchor` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))
- `WeldmentTableAnchor` — Drawing feature in the API type table ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html))

### Motion and simulation

- `AEM3DContact` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMGravity` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMLinearDamper` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMLinearMotor` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMLinearSpring` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMRotationalMotor` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMTorque` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMTorsionalDamper` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMTorsionalSpring` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `SimPlotFeature` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `SimPlotXAxisFeature` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `SimPlotYAxisFeature` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `SimResultFolder` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))

### Pattern

- `DerivedCirPattern` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/HIDD_DVE_COMPPAT_DERIVED.htm))
- `DerivedHolePattern` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/c_component_patterns.htm))
- `DerivedLPattern` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/HIDD_DVE_COMPPAT_DERIVED.htm))
- `LocalChainPattern` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/r_Assembly_Toolbar.htm))
- `LocalCirPattern` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/c_component_patterns.htm))
- `LocalCurvePattern` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/HIDD_DVE_COMPPAT_CURVE.htm))
- `LocalLPattern` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/c_component_patterns.htm))
- `LocalSketchPattern` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/HIDD_DVE_COMPPAT_SKETCH.htm))

### Reference geometry

- `GroundPlane` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/r_ground_plane_propertymanager.htm))

### Unclassified

- `AEMLinearForce` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMLinearMotionSpring` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AEMTorsionalMotionSpring` — Assembly motion-study feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_starting_new_motion_study.htm))
- `AbsoluteView` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `AuxiliaryView` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `BeltAndChain` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_Creating_a_Belt_Chain_Assembly_Feature.htm))
- `CenterMark` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `DetailView` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `DrSheet` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `HoleTableFeature` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `MateController` — Assembly document or component feature ([SOLIDWORKS Help](https://help.solidworks.com/2025/english/SolidWorks/sldworks/t_assembly_mate_controller_add_position.htm))
- `RelativeView` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `RevisionTableFeature` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `SectionAssemView` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `SectionPartView` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))
- `UnfoldedView` — Drawing view, sheet, markup, or table enum ([SOLIDWORKS Help](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html))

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
| `IFeatureManager.FeatureCutThicken` | configured | `Thicken`, `ThickenCut` |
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
| `IFeatureManager.FeatureFillPattern` | configured | `APattern` |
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
| `IFeatureManager.InsertFlattenSurface2` | configured | `FlattenSurface` |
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
| `IFeatureManager.InsertRuledSurfaceFromEdge2` | configured | `RuledSrfFromEdge` |
| `IFeatureManager.InsertSaveOutBodies` | no type link in help |  |
| `IFeatureManager.InsertScale` | documented interface candidates | `Scale` |
| `IFeatureManager.InsertSecurityNote` | documented interface candidates | `MacroFeature` |
| `IFeatureManager.InsertSewRefSurface` | configured | `SewRefSurface` |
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
| `IFeatureManager.InsertSheetMetalLoftedBend2` | configured | `Blend`, `BlendCut`, `LoftedBend`, `SheetMetal` |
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
| `IModelDoc2.InsertCutSurface` | configured | `SurfCut` |
| `IModelDoc2.InsertDome` | configured | `Dome` |
| `IModelDoc2.InsertProjectedSketch2` | configured | `RefCurve` |
| `IModelDoc2.InsertRadiateSurface` | configured | `RadiateRefSurface` |
| `IModelDoc2.InsertRip` | configured | `Rip` |
| `IModelDoc2.InsertSplitLineProject` | configured | `PLine` |
