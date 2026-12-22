// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed partial class SolidWorksCapture
{
    Dictionary<string,object> ProgramMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        if(UsesBoundarySelections(Program)) {
            if(!Object.ReferenceEquals(app.IActiveDoc2,Document)) {
                int Error=0;
                var Activated=app.ActivateDoc3(Document.GetTitle(),false,(int)swRebuildOnActivation_e.swDontRebuildActiveDoc,ref Error);
                Check(Object.ReferenceEquals(Activated,Document) && (Error==0 || Error==(int)swActivateDocError_e.swDocNeedsRebuildWarning),
                    "Activate boundary measurement document without rebuilding: error="+Error);
            }
            var Frame=app.Frame() as IFrame;
            Check(Frame!=null && app.Visible && Document.Visible,"Boundary measurement requires a visible model document");
            ActivateVisiblePartModelWindow(Frame,Document);
        }
        var Reading=ProgramMeasureCore(Document,Label,Program);
        if(!Reading.ContainsKey("parameter_bindings")) {
            var Bindings=new Dictionary<string,object>();
            foreach(var Binding in MapValue(Program["bindings"])) {
                var Contract=MapValue(Binding.Value);
                string OwnerName=TextValue(Contract,"owner"), FieldName=TextValue(Contract,"field");
                var Feature=Features(Document).Single(Found=>Found.Name==OwnerName);
                Bindings[Binding.Key]=Row("owner",OwnerName,"field",FieldName,"value",BindingValue(Feature,FieldName));
            }
            Reading["parameter_bindings"]=Bindings;
        }
        return Reading;
    }

    Dictionary<string,object> ProgramMeasureCore(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        if(IsFeatureInsertProgram(Program)) return FeatureInsertMeasure(Document,Label,Program);
        if(IsSheetFoldProgram(Program)) return TextValue(MapValue(Program["operation"]),"mode")=="fold"?SheetFoldMeasure(Document,Label):SheetUnfoldMeasure(Document,Label);
        if(IsSheetFlatPatternProgram(Program)) return TextValue(MapValue(Program["operation"]),"kind")=="sheet_flat_config"?SheetFlatConfigMeasure(Document,Label):SheetFlatPatternMeasure(Document,Label);
        if(IsSheetEdgeFlangeProgram(Program)) return SheetEdgeFlangeMeasure(Document,Label);
        if(IsCircularLoftProgram(Program)) return CircularLoftMeasure(Document,Label,Program);
        if(IsSquarePatchProgram(Program)) return SquarePatchMeasure(Document,Label,Program);
        if(IsLoftPairProgram(Program)) return LoftPairMeasure(Document,Label,Program);
        if(IsCurveProgram(Program)) return CurveMeasure(Document,Label,Program);
        if(IsGuidedPatternProgram(Program)) return GuidedPatternMeasure(Document,Label,Program);
        if(IsSketchBlockProgram(Program)) return SketchBlockMeasure(Document,Label);
        if(IsCutSweepProgram(Program)) return CutSweepMeasure(Document,Label);
        if(IsThinSweepProgram(Program)) return ThinSweepMeasure(Document,Label);
        if(IsSurfaceSweepProgram(Program)) return SurfaceSweepMeasure(Document,Label);
        if(IsBossSweepProgram(Program)) return BossSweepMeasure(Document,Label);
        if(IsRevolveSurfaceProgram(Program)) return RevolveSurfaceMeasure(Document,Label);
        if(IsExtrudeSurfaceProgram(Program)) return ExtrudeSurfaceMeasure(Document,Label);
        if(IsThickenSurfaceProgram(Program)) return ThickenSurfaceMeasure(Document,Label);
        if(IsExtendSurfaceProgram(Program)) return ExtendSurfaceMeasure(Document,Label);
        if(IsOffsetSurfaceProgram(Program)) return OffsetSurfaceMeasure(Document,Label);
        if(IsPlanarSurfaceProgram(Program)) return PlanarSurfaceMeasure(Document,Label);
        if(IsConvertFaceEdgesProgram(Program)) return ConvertFaceEdgesMeasure(Document,Label);
        if(IsMassReferenceProgram(Program)) return MassReferenceMeasure(Document,Label);
        if(IsFaceSketchProgram(Program)) return FaceSketchMeasure(Document,Label);
        if(IsSheetJogProgram(Program)) return SheetJogMeasure(Document,Label);
        if(IsSheetSketchedBendProgram(Program)) return SheetSketchedBendMeasure(Document,Label);
        if(IsSheetBreakCornerProgram(Program)) return SheetBreakCornerMeasure(Document,Label);
        if(IsSheetCrossBreakProgram(Program)) return SheetCrossBreakMeasure(Document,Label);
        if(IsSheetConvertProgram(Program)) return SheetConvertMeasure(Document,Label);
        if(IsSheetTabProgram(Program)) return SheetTabMeasure(Document,Label);
        if(IsSheetParametersProgram(Program)) return SheetBaseMeasure(Document,Label);
        if(IsSheetBaseProgram(Program)) return SheetBaseMeasure(Document,Label);
        if(IsFaceDeleteProgram(Program)) return FaceDeleteMeasure(Document,Label,Program);
        if(IsFaceEditProgram(Program)) return FaceEditMeasure(Document,Label,Program);
        if(IsFeaturePatternProgram(Program)) return FeaturePatternMeasure(Document,Label,Program);
        if(IsFixedFilletProgram(Program)) return FixedFilletMeasure(Document,Label,Program);
        if(IsFixedChamferProgram(Program)) return FixedChamferMeasure(Document,Label,Program);
        if(IsBodyOpsProgram(Program)) return BodyOpsMeasure(Document,Label,Program);
        if(IsCombineProgram(Program)) return CombineMeasure(Document,Label,Program);
        if(IsReferenceProgram(Program)) return ReferenceProgramRead(Document,Label,Program);
        if(IsRelationProgram(Program)) return RelationMeasure(Document,Label);
        if(IsSketchProgram(Program)) return SketchMeasure(Document,Label,Program);
        var Reading=Measure(Document,Label,false);
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        bool Mirroring=TextValue(MapValue(Program["operation"]),"kind")=="mirror_body";
        Check(Bodies.Length==(Mirroring?2:1),"Written solid recipe body count differs");
        Reading["surface_body_count"]=Array(((IPartDoc)Document).GetBodies2(1,false)).Length;
        if(Mirroring) {
            var Masses=Bodies.Select(MirrorMass).ToArray();double Volume=Masses.Sum(Mass=>Mass[3]);
            Reading["volume_mm3"]=Volume*1e9;
            Reading["center_of_mass_mm"]=Enumerable.Range(0,3).Select(Index=>Masses.Sum(Mass=>Mass[3]*Mass[Index])/Volume*1000).ToArray();
            Reading["mirror_bodies"]=Bodies.Select((Body,Index)=>MirrorBodyWitness(Body,Masses[Index])).ToArray();
        }
        var Bounds=new double[6];
        for(int Index=0;Index<6;Index++) {
            var Direction=new double[3]; Direction[Index%3]=Index<3?-1:1;
            var Values=new List<double>();
            foreach(var Body in Bodies) {
                double First=0,Second=0,Third=0;
                Check(Body.GetExtremePoint(Direction[0],Direction[1],Direction[2],out First,out Second,out Third),"Measure native body extreme");
                Values.Add(new[]{First,Second,Third}[Index%3]*1000);
            }
            Bounds[Index]=Index<3?Values.Min():Values.Max();
        }
        Reading["bounds_mm"]=Bounds;
        if(IsEdgeProgram(Program) || new[]{"simple_hole","shell","move_body","scale_body","draft_neutral","mirror_body"}.Contains(TextValue(MapValue(Program["operation"]),"kind"))) Reading["solid_body_names"]=Bodies.Select(Body=>Body.Name).ToArray();
        var Tree=new List<object>();
        var Sketches=new List<object>();
        foreach(var Feature in Features(Document)) {
            bool Warning=false;
            int Error=Feature.GetErrorCode2(out Warning);
            object Definition=Feature.GetDefinition();
            object Operation=null;
            if(Definition is IChamferFeatureData2 && Feature.GetTypeName2()=="Chamfer") Operation=ChamferReading(Document,(IChamferFeatureData2)Definition);
            else if(Definition is ISimpleFilletFeatureData2) Operation=FilletReading(Document,(ISimpleFilletFeatureData2)Definition);
            if(Definition is IMirrorSolidFeatureData) Operation=MirrorReading(Document,Feature,(IMirrorSolidFeatureData)Definition);
            if(Definition is IDraftFeatureData2) Operation=DraftReading(Document,(IDraftFeatureData2)Definition);
            if(Definition is IScaleFeatureData) Operation=ScaleReading(Document,(IScaleFeatureData)Definition);
            if(Definition is IMoveCopyBodyFeatureData) Operation=MoveReading(Document,(IMoveCopyBodyFeatureData)Definition);
            if(Definition is IShellFeatureData) Operation=ShellReading(Document,(IShellFeatureData)Definition);
            if(Definition is ISimpleHoleFeatureData2) Operation=HoleReading(Document,(ISimpleHoleFeatureData2)Definition);
            else if(Definition is IExtrudeFeatureData2) Operation=ExtrudeReading(Document,(IExtrudeFeatureData2)Definition);
            if(Definition is IRevolveFeatureData2) {
                var Revolve=(IRevolveFeatureData2)Definition;
                var RevolutionReading=Row("kind","revolve","type",Revolve.Type,"angle1_rad",Revolve.GetRevolutionAngle(true),
                    "angle2_rad",Revolve.GetRevolutionAngle(false),"reverse_direction",Revolve.ReverseDirection,
                    "axis_type",Revolve.GetAxisType(),"thin",Revolve.IsThinFeature(),"thin_type",Revolve.ThinWallType,
                    "thickness1_m",Revolve.GetWallThickness(true),"thickness2_m",Revolve.GetWallThickness(false),"merge",Revolve.Merge);
                RevolutionReading["selected_axis"]=RevolveAxisIdentity(Document,Revolve);
                Operation=RevolutionReading;
            }
            var DimensionsRead=Dimensions(Feature).Select(Dimension=>Row("name",Dimension.Name,"full_name",Dimension.FullName,
                "driven_state",Dimension.DrivenState,"system_value",Dimension.SystemValue)).ToArray();
            Tree.Add(Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),
                "error_code",Error,"warning",Warning,"dimensions",DimensionsRead,"operation",Operation,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()));
            if(Feature.GetTypeName2()=="ProfileFeature") {
                var Sketch=(ISketch)Feature.GetSpecificFeature2();
                var SketchRow=MapValue(Sketch.GetSketchRegionCount()>0?DescribeSketch(Document,Feature,Sketch):OpenSketchRead(Feature,Sketch));
                SketchRow["support_face_owner"]=SketchFaceOwner(Sketch);
                SketchRow["support_face_identity"]=SketchFaceIdentity(Document,Sketch);
                SketchRow["contours"]=ProfileContours(Sketch);
                SketchRow["normal_world"]=ProgramNormal(Sketch);
                if(Sketch.GetSketchRegionCount()>0) SketchRow["profile_topology"]=ProfileTopologyRead(Sketch);
                Sketches.Add(SketchRow);
            }
        }
        Reading["feature_tree"]=Tree;
        Reading["sketches"]=Sketches;
        var Bindings=new Dictionary<string,object>();
        foreach(var Binding in MapValue(Program["bindings"])) {
            var Contract=MapValue(Binding.Value);
            string OwnerName=TextValue(Contract,"owner"), FieldName=TextValue(Contract,"field");
            var Feature=Features(Document).Single(Found=>Found.Name==OwnerName);
            Bindings[Binding.Key]=Row("owner",OwnerName,"field",FieldName,"value",BindingValue(Feature,FieldName,!IsEdgeProgram(Program) && !new[]{"simple_hole","shell","move_body","scale_body","draft_neutral","mirror_body"}.Contains(TextValue(MapValue(Program["operation"]),"kind")) && IsFrameFlip(Document)));
        }
        Reading["parameter_bindings"]=Bindings;
        return Reading;
    }

    static object ExtrudeReading(IModelDoc2 Document,IExtrudeFeatureData2 Extrude)
    {
        object Reference=null;
        object SelectedProfiles=null;
        int ReferenceType=0;
        if(Extrude.GetEndCondition(true)==4) {
            Check(Extrude.AccessSelections(Document,null),"Access native extrusion references");
            try {
                Reference=Extrude.GetEndConditionReference(true,out ReferenceType);
                SelectedProfiles=SelectedProfileRead(Extrude);
            }
            finally { Extrude.ReleaseSelectionAccess(); }
        }
        var Feature=Reference as IFeature;
        return Row("kind","extrude","end1",Extrude.GetEndCondition(true),"end2",Extrude.GetEndCondition(false),
            "depth1_m",Extrude.GetDepth(true),"depth2_m",Extrude.GetDepth(false),"reverse_direction",Extrude.ReverseDirection,
            "both_directions",Extrude.BothDirections,"from_type",Extrude.FromType,"offset_m",Extrude.FromOffsetDistance,
            "offset_reverse",Extrude.FromOffsetReverse,"thin",Extrude.IsThinFeature(),"thin_type",Extrude.ThinWallType,
            "thickness1_m",Extrude.GetWallThickness(true),"thickness2_m",Extrude.GetWallThickness(false),"merge",Extrude.Merge,
            "end_reference_type",ReferenceType,"end_reference_name",Feature==null?null:Feature.Name,
            "selected_profile_topology",SelectedProfiles);
    }
}
