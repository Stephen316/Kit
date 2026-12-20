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

public sealed partial class SolidWorksCapture
{
    static double BindingValue(IFeature Feature,string FieldPath,bool FrameFlip=false)
    {
        string FieldName=FieldPath.Split('.').Last();
        object Definition=Feature.GetDefinition();
        var Extrude=Definition as IExtrudeFeatureData2;
        var Revolve=Definition as IRevolveFeatureData2;
        var Fillet=Definition as ISimpleFilletFeatureData2;
        if(FieldPath=="face_chamfer.distance" && Fillet!=null) return Fillet.DefaultRadius*1000;
        if(FieldPath=="corner.distance" && Definition is IBreakCornerFeatureData) return ((IBreakCornerFeatureData)Definition).Distance*1000;
        if(FieldPath=="sheet.thickness") {
            if(Definition is IBaseFlangeFeatureData) return ((IBaseFlangeFeatureData)Definition).Thickness*1000;
            if(Definition is ISheetMetalFeatureData) return ((ISheetMetalFeatureData)Definition).Thickness*1000;
        }
        if(FieldPath=="surface.distance") {
            if(Definition is ISurfaceOffsetFeatureData) return ((ISurfaceOffsetFeatureData)Definition).Distance*1000;
            if(Definition is ISurfaceExtendFeatureData) return ((ISurfaceExtendFeatureData)Definition).Distance*1000;
        }
        if(FieldPath=="surface.thickness" && Definition is IThickenFeatureData) return ((IThickenFeatureData)Definition).Thickness*1000;
        if(FieldPath=="face.distance" && Definition is IMoveFaceFeatureData) {
            var Move=(IMoveFaceFeatureData)Definition;
            Check(Move.MoveType==0 || Move.MoveType==1,"Face distance binding requires offset or translation");
            return (Move.MoveType==1?((double[])Move.TriadTranslationParameters)[0]:Move.Distance)*1000;
        }
        if(FieldName=="angle_deg" && Definition is IDraftFeatureData2) return ((IDraftFeatureData2)Definition).Angle*180/Math.PI;
        if(FieldName=="factor" && Definition is IScaleFeatureData) return ((IScaleFeatureData)Definition).ScaleUniform;
        if(FieldName=="dx_mm" && Definition is IMoveCopyBodyFeatureData) {
            var Move=(IMoveCopyBodyFeatureData)Definition;
            Check(Move.TransformType==MoveTranslation,"Read translation binding before its axes");
            return Move.TransformX*1000;
        }
        if(FieldName=="diameter_mm" && Definition is ISimpleHoleFeatureData2) return ((ISimpleHoleFeatureData2)Definition).Diameter*1000;
        if(FieldName=="distance_mm" && Definition is IChamferFeatureData2) return ((IChamferFeatureData2)Definition).GetEdgeChamferDistance(0)*1000;
        if(FieldName=="radius_mm" && Fillet!=null) return Fillet.DefaultRadius*1000;
        if(FieldName=="offset_mm" && Extrude!=null) return Extrude.FromOffsetDistance*1000*((Extrude.FromOffsetReverse^FrameFlip)?-1:1);
        if(FieldName=="depth1_mm" && Extrude!=null) return Extrude.GetDepth(true)*1000;
        if(FieldName=="depth2_mm" && Extrude!=null) return Extrude.GetDepth(false)*1000;
        if(FieldName=="angle1_deg" && Revolve!=null) return Revolve.GetRevolutionAngle(true)*180/Math.PI;
        if(FieldName=="angle2_deg" && Revolve!=null) return Revolve.GetRevolutionAngle(false)*180/Math.PI;
        if(FieldName=="thickness_mm" && Definition is IShellFeatureData) return ((IShellFeatureData)Definition).Thickness*1000;
        if(FieldName=="thickness_mm") {
            if(Extrude!=null) return Extrude.GetWallThickness(true)*1000;
            if(Revolve!=null) return Revolve.GetWallThickness(true)*1000;
        }
        var Dimension=Dimensions(Feature).Single(Found=>Found.Name==FieldName);
        Check(Dimension.DrivenState==2,"Recipe binding must own a driving dimension");
        return Dimension.SystemValue*(FieldName.EndsWith("_deg")?180/Math.PI:1000);
    }

    static IDimension SketchDriver(IFeature Owner,Dictionary<string,object> Program,string Parameter)
    {
        if(TextValue(MapValue(Program["profile"]),"recipe")!="dim-linked" || Parameter!="len_mm")
            return Dimensions(Owner).Single(Found=>Found.Name==Parameter);
        var Candidates=new List<IDimension>(); var Named=new List<IDimension>(); var Seen=new List<string>(); var Linked=new List<IDimension>();
        for(object Item=Owner.GetFirstDisplayDimension();Item!=null;Item=Owner.GetNextDisplayDimension(Item)) {
            var Display=(IDisplayDimension)Item; string Text=Display.IsLinked?Display.GetLinkedText():null;
            Seen.Add(((IDimension)Display.GetDimension2(0)).Name+"/"+Display.IsLinked+"/"+Text);
            // linked values can come back qualified, so the shared name is matched as a prefix
            if(!Display.IsLinked || Text==null || !Text.StartsWith("SharedSketchLength")) continue;
            Linked.Add((IDimension)Display.GetDimension2(0));
            if(((IDimension)Display.GetDimension2(0)).Name==Parameter) Named.Add((IDimension)Display.GetDimension2(0));
            var Annotation=Display.GetAnnotation() as IAnnotation;
            if(Annotation==null) continue;
            var Segments=Array(Annotation.GetAttachedEntities3()).Select(Value=>Value as ISketchSegment).Where(Value=>Value!=null).ToArray();
            if(Segments.Length!=1) continue;
            var Line=Segments[0] as ISketchLine;
            if(Line==null) continue;
            var Start=Line.IGetStartPoint2(); var End=Line.IGetEndPoint2();
            if((Math.Abs(Start.X)<1e-8 && Math.Abs(Start.Y)<1e-8) || (Math.Abs(End.X)<1e-8 && Math.Abs(End.Y)<1e-8))
                Candidates.Add((IDimension)Display.GetDimension2(0));
        }
        if(Candidates.Count!=1 && Named.Count==1) return Named[0];
        // SOLIDWORKS renames linked dimensions to their shared name and either one drives the one shared value
        if(Candidates.Count==0 && Linked.Count>=2) return Linked[0];
        Check(Candidates.Count==1,"Linked driver must own the origin line: candidates "+Candidates.Count+" named "+Named.Count+" seen "+string.Join(";",Seen));
        return Candidates[0];
    }

    void ProgramEdit(IModelDoc2 Document,Dictionary<string,object> Program,string Parameter,double Value)
    {
        if(IsFixedChamferProgram(Program)) { FixedChamferEdit(Document,Program,Parameter,Value); return; }
        if(IsFeatureInsertProgram(Program)) { FeatureInsertEdit(Document,Program,Parameter,Value); return; }
        if(IsBossSweepProgram(Program)) { BossSweepEdit(Document,Parameter,Value); return; }
        if(IsThickenSurfaceProgram(Program)) { ThickenSurfaceEdit(Document,Parameter,Value); return; }
        if(IsExtendSurfaceProgram(Program)) { ExtendSurfaceEdit(Document,Parameter,Value); return; }
        if(IsOffsetSurfaceProgram(Program)) { OffsetSurfaceEdit(Document,Parameter,Value); return; }
        if(IsPlanarSurfaceProgram(Program)) { PlanarSurfaceEdit(Document,Parameter,Value); return; }
        if(IsMassReferenceProgram(Program)) { MassReferenceEdit(Document,Parameter,Value); return; }
        if(IsSheetBreakCornerProgram(Program)) { SheetBreakCornerEdit(Document,Parameter,Value); return; }
        if(IsSheetParametersProgram(Program)) { Check(Parameter=="thickness_mm","Invalid sheet parameter edit"); SetSheetParameters(Document,Value); return; }
        if(IsSheetBaseProgram(Program)) { SheetBaseEdit(Document,Parameter,Value); return; }
        if(IsFaceEditProgram(Program)) { FaceEditEdit(Document,Program,Parameter,Value); return; }
        if(IsBodyOpsProgram(Program) && TextValue(MapValue(Program["operation"]),"method")=="split") {
            Check(Parameter=="split_x_mm" && Value>=5 && Value<=35,"Split position outside supported domain");
            var Plane=Features(Document).Single(Found=>Found.Name=="SplitPlane");
            var Driver=Dimensions(Plane).Single(Found=>Found.Name=="split_x_mm");
            SetDrivingDimension(Document,Driver,"Set split plane offset",Value*.001); return;
        }
        if(IsFeaturePatternProgram(Program)) { FeaturePatternEdit(Document,Program,Parameter,Value); return; }
        if(IsReferenceProgram(Program)) { ReferenceProgramEdit(Document,Program,Parameter,Value); return; }
        if(IsSketchProgram(Program)) {
            var Owner=Features(Document).Single(Found=>Found.Name=="RecipeProfile");
            var Driver=SketchDriver(Owner,Program,Parameter);
            if(TextValue(MapValue(Program["profile"]),"recipe")=="sk-linear-pattern")
                Check(Parameter=="spacing_mm" && Value>=5 && Value<=100,"Linear pattern spacing edit outside supported domain");
            Check(Value>=1 && Value<=1000,"Sketch edit outside supported domain");
            SetDrivingDimension(Document,Driver,"Set owned sketch driving dimension",Value*(Parameter.EndsWith("_deg")?Math.PI/180:.001));
            return;
        }
        var Binding=MapValue(MapValue(Program["bindings"])[Parameter]);
        bool FrameFlip=!IsEdgeProgram(Program) && !new[]{"simple_hole","shell","move_body","scale_body","draft_neutral","mirror_body"}.Contains(TextValue(MapValue(Program["operation"]),"kind")) && IsFrameFlip(Document);
        string OwnerName=TextValue(Binding,"owner"), FieldName=TextValue(Binding,"field").Split('.').Last();
        var Feature=Features(Document).Single(Found=>Found.Name==OwnerName);
        object Definition=Feature.GetDefinition();
        var Extrude=Definition as IExtrudeFeatureData2;
        var Revolve=Definition as IRevolveFeatureData2;
        if(Extrude!=null) {
            EditDefinition<IExtrudeFeatureData2>(Document,Feature,"Modify typed extrusion owner",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{
                if(FieldName=="offset_mm") { Data.FromOffsetDistance=Math.Abs(Value)*.001; Data.FromOffsetReverse=(Value<0)^FrameFlip; }
                else if(FieldName=="depth1_mm" || FieldName=="depth2_mm") Data.SetDepth(FieldName=="depth1_mm",Value*.001);
                else if(FieldName=="thickness_mm") Data.SetWallThickness(true,Value*.001);
                else Check(false,"Unsupported extrusion edit binding");
            },Data=>new object[]{FieldName=="offset_mm" ? Data.FromOffsetDistance*1000*((Data.FromOffsetReverse^FrameFlip)?-1:1) :
                FieldName=="thickness_mm" ? 1000*Data.GetWallThickness(true) : 1000*Data.GetDepth(FieldName=="depth1_mm")},new object[]{Value});
        } else if(Revolve!=null) {
            EditDefinition<IRevolveFeatureData2>(Document,Feature,"Modify typed revolution owner",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{
                if(FieldName=="angle1_deg" || FieldName=="angle2_deg") Data.SetRevolutionAngle(FieldName=="angle1_deg",Value*Math.PI/180);
                else if(FieldName=="thickness_mm") Data.SetWallThickness(true,Value*.001);
                else Check(false,"Unsupported revolution edit binding");
            },Data=>new object[]{FieldName=="thickness_mm" ? 1000*Data.GetWallThickness(true) : Data.GetRevolutionAngle(FieldName=="angle1_deg")*180/Math.PI},new object[]{Value});
        } else if(Definition is IDraftFeatureData2 && Feature.GetTypeName2()=="Draft") {
            Check(FieldName=="angle_deg" && Value>=1 && Value<=10,"Modify typed neutral draft angle outside the bounded domain");
            EditDefinition<IDraftFeatureData2>(Document,Feature,"Modify typed neutral draft angle",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{
                Check(Data.Type==0 && Data.ReverseDirection && Data.FacePropagation==0 && !Data.AllowReducedAngle,"Edit only the authored neutral draft owner");
                Data.Angle=Value*Math.PI/180;
            },Data=>new object[]{Data.Angle},new object[]{Value*Math.PI/180});
        } else if(Definition is IScaleFeatureData && Feature.GetTypeName2()=="Scale") {
            Check(FieldName=="factor" && Value>=1.25 && Value<=3,"Modify typed uniform origin body scale outside the bounded domain");
            EditDefinition<IScaleFeatureData>(Document,Feature,"Modify typed uniform origin body scale",
            (Data,Doc,Component)=>Data.AccessSelections(NativeCast<ModelDoc2>(Doc),(Component2)Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{
                Check(Data.Type==ScaleAboutOrigin && Data.IsUniform,"Edit only the authored uniform origin scale owner");
                Data.ScaleUniform=Value;
            },Data=>new object[]{Data.ScaleUniform},new object[]{Value});
        } else if(Definition is IMoveCopyBodyFeatureData && Feature.GetTypeName2()=="MoveCopyBody") {
            Check(FieldName=="dx_mm" && Value>=5 && Value<=20,"Modify typed positive-X body movement outside the bounded domain");
            EditDefinition<IMoveCopyBodyFeatureData>(Document,Feature,"Modify typed positive-X body movement",
            (Data,Doc,Component)=>Data.AccessSelections(NativeCast<ModelDoc2>(Doc),(Component2)Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{
                Check(Data.TransformType==MoveTranslation && !Data.Copy,"Edit only the authored translation owner");
                Data.TransformX=Value*.001;
            },Data=>new object[]{Data.TransformType,Data.TransformX},new object[]{MoveTranslation,Value*.001});
        } else if(Definition is IShellFeatureData && Feature.GetTypeName2()=="Shell") {
            Check(FieldName=="thickness_mm" && Value>=.5 && Value<=3,"Modify typed inward shell owner outside the bounded domain");
            EditDefinition<IShellFeatureData>(Document,Feature,"Modify typed inward shell owner",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>Data.Thickness=Value*.001,Data=>new object[]{Data.Thickness},new object[]{Value*.001});
        } else if(Definition is ISimpleHoleFeatureData2) {
            Check(FieldName=="diameter_mm" && Value>=4 && Value<=8,"Modify typed simple hole owner outside the bounded domain");
            EditDefinition<ISimpleHoleFeatureData2>(Document,Feature,"Modify typed simple hole owner",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>Data.Diameter=Value*.001,Data=>new object[]{Data.Diameter},new object[]{Value*.001});
        } else if(Definition is IChamferFeatureData2 && Feature.GetTypeName2()=="Chamfer") {
            Check(FieldName=="distance_mm" && Value>=.5 && Value<=5,"Modify typed angle-distance chamfer owner outside the bounded domain");
            EditDefinition<IChamferFeatureData2>(Document,Feature,"Modify typed angle-distance chamfer owner",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>Data.SetEdgeChamferDistance(0,Value*.001),Data=>new object[]{Data.GetEdgeChamferDistance(0)},new object[]{Value*.001});
        } else if(Definition is ISimpleFilletFeatureData2) {
            Check(FieldName=="radius_mm" && Value>=.5 && Value<=5,"Modify typed constant-radius fillet owner outside the bounded domain");
            EditDefinition<ISimpleFilletFeatureData2>(Document,Feature,"Modify typed constant-radius fillet owner",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>Data.DefaultRadius=Value*.001,Data=>new object[]{Data.DefaultRadius},new object[]{Value*.001});
        } else {
            var Dimension=Dimensions(Feature).Single(Found=>Found.Name==FieldName);
            SetDrivingDimension(Document,Dimension,"Set owned recipe driving dimension",Value*(FieldName.EndsWith("_deg")?Math.PI/180:.001));
        }
        double Actual=BindingValue(Feature,TextValue(Binding,"field"),FrameFlip);
        Check(Math.Abs(Actual-Value)<1e-7,"Native edited property requested "+Value+", read back "+Actual);
    }
}
