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

    // some feature data report a modified definition yet keep the old value, so the feature's own driving dimension holding that value is set instead
    static void EnsureFeatureLength(IModelDoc2 Document,IFeature[] Owners,Func<double> Read,double Old,double Requested,string Label)
    {
        if(Math.Abs(Read()-Requested)<1e-9) return;
        // feature owned values such as sheet thickness can report an unknown driven state, so only driven dimensions are excluded
        var All=Owners.SelectMany(Owner=>Dimensions(Owner)).ToArray();
        var Drivers=All.Where(Found=>Found.DrivenState!=1 && Math.Abs(Found.SystemValue-Old)<1e-9).ToArray();
        Check(Drivers.Length==1 && Drivers[0].SetSystemValue3(Requested,1,null)==0,Label+" kept "+Read()+" with "+Drivers.Length+" matching drivers of "
            +string.Join(",",All.Select(Found=>Found.FullName+"/"+Found.DrivenState+"/"+Found.SystemValue)));
        Rebuild(Document);
        Check(Math.Abs(Read()-Requested)<1e-9,Label+" kept "+Read()+" after its driver was set");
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
            Check(Driver.DrivenState==2 && Driver.SetSystemValue3(Value*.001,1,null)==0,"Set split plane offset");
            Rebuild(Document); return;
        }
        if(IsFeaturePatternProgram(Program)) { FeaturePatternEdit(Document,Program,Parameter,Value); return; }
        if(IsReferenceProgram(Program)) { ReferenceProgramEdit(Document,Program,Parameter,Value); return; }
        if(IsSketchProgram(Program)) {
            var Owner=Features(Document).Single(Found=>Found.Name=="RecipeProfile");
            var Driver=SketchDriver(Owner,Program,Parameter);
            if(TextValue(MapValue(Program["profile"]),"recipe")=="sk-linear-pattern")
                Check(Parameter=="spacing_mm" && Value>=5 && Value<=100,"Linear pattern spacing edit outside supported domain");
            Check(Driver.DrivenState==2 && Value>=1 && Value<=1000 && Driver.SetSystemValue3(Value*(Parameter.EndsWith("_deg")?Math.PI/180:.001),1,null)==0,"Set owned sketch driving dimension");
            Rebuild(Document);
            return;
        }
        var Binding=MapValue(MapValue(Program["bindings"])[Parameter]);
        bool FrameFlip=!IsEdgeProgram(Program) && !new[]{"simple_hole","shell","move_body","scale_body","draft_neutral","mirror_body"}.Contains(TextValue(MapValue(Program["operation"]),"kind")) && IsFrameFlip(Document);
        string OwnerName=TextValue(Binding,"owner"), FieldName=TextValue(Binding,"field").Split('.').Last();
        var Feature=Features(Document).Single(Found=>Found.Name==OwnerName);
        object Definition=Feature.GetDefinition();
        var Extrude=Definition as IExtrudeFeatureData2;
        var Revolve=Definition as IRevolveFeatureData2;
        bool Edited=false;
        if(Extrude!=null) {
            Check(Extrude.AccessSelections(Document,null),"Access editable extrusion owner");
            bool Access=true;
            try {
                if(FieldName=="offset_mm") { Extrude.FromOffsetDistance=Math.Abs(Value)*.001; Extrude.FromOffsetReverse=(Value<0)^FrameFlip; Edited=true; }
                if(FieldName=="depth1_mm" || FieldName=="depth2_mm") { Extrude.SetDepth(FieldName=="depth1_mm",Value*.001); Edited=true; }
                if(FieldName=="thickness_mm") { Extrude.SetWallThickness(true,Value*.001); Edited=true; }
                Check(Edited,"Unsupported extrusion edit binding");
                bool Modified=Feature.ModifyDefinition(Definition,Document,null);
                Access=false;
                Check(Modified,"Modify typed extrusion owner");
            } finally { if(Access) Extrude.ReleaseSelectionAccess(); }
        } else if(Revolve!=null) {
            Check(Revolve.AccessSelections(Document,null),"Access editable revolution owner");
            bool Access=true;
            try {
                if(FieldName=="angle1_deg" || FieldName=="angle2_deg") { Revolve.SetRevolutionAngle(FieldName=="angle1_deg",Value*Math.PI/180); Edited=true; }
                if(FieldName=="thickness_mm") { Revolve.SetWallThickness(true,Value*.001); Edited=true; }
                Check(Edited,"Unsupported revolution edit binding");
                bool Modified=Feature.ModifyDefinition(Definition,Document,null);
                Access=false;
                Check(Modified,"Modify typed revolution owner");
            } finally { if(Access) Revolve.ReleaseSelectionAccess(); }
        } else if(Definition is IDraftFeatureData2 && Feature.GetTypeName2()=="Draft") {
            Check(FieldName=="angle_deg" && !double.IsNaN(Value) && !double.IsInfinity(Value) && Value>=1 && Value<=10,"Draft edit is outside the bounded angle domain");
            var Draft=(IDraftFeatureData2)Definition;Check(Draft.AccessSelections(Document,null),"Access editable neutral draft owner");bool Access=true;
            try {
                Check(Draft.Type==0 && Draft.ReverseDirection && Draft.FacePropagation==0 && !Draft.AllowReducedAngle,"Edit only the authored neutral draft owner");
                Draft.Angle=Value*Math.PI/180;bool Modified=Feature.ModifyDefinition(Draft,Document,null);Access=false;Check(Modified,"Modify typed neutral draft angle");
            } finally { if(Access) Draft.ReleaseSelectionAccess(); }
        } else if(Definition is IScaleFeatureData && Feature.GetTypeName2()=="Scale") {
            Check(FieldName=="factor" && !double.IsNaN(Value) && !double.IsInfinity(Value) && Value>=1.25 && Value<=3,"Scale edit is outside the bounded factor domain");
            var Scale=(IScaleFeatureData)Definition;
            Check(Scale.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access editable native body scale");
            bool Access=true;
            try {
                Check(Scale.Type==ScaleAboutOrigin && Scale.IsUniform,"Edit only the authored uniform origin scale owner");
                Scale.ScaleUniform=Value;
                bool Modified=Feature.ModifyDefinition(Definition,Document,null);
                Access=false;
                Check(Modified,"Modify typed uniform origin body scale");
            } finally { if(Access) Scale.ReleaseSelectionAccess(); }
        } else if(Definition is IMoveCopyBodyFeatureData && Feature.GetTypeName2()=="MoveCopyBody") {
            Check(FieldName=="dx_mm" && Value>=5 && Value<=20,"Move edit is outside the bounded positive-X domain");
            var Move=(IMoveCopyBodyFeatureData)Definition;
            Check(Move.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access editable native body movement");
            bool Access=true;
            try {
                Check(Move.TransformType==MoveTranslation && !Move.Copy,"Edit only the authored translation owner");
                Move.TransformType=MoveTranslation;
                Move.TransformX=Value*.001;
                bool Modified=Feature.ModifyDefinition(Definition,Document,null);
                Access=false;
                Check(Modified,"Modify typed positive-X body movement");
            } finally { if(Access) Move.ReleaseSelectionAccess(); }
        } else if(Definition is IShellFeatureData && Feature.GetTypeName2()=="Shell") {
            Check(FieldName=="thickness_mm" && Value>=.5 && Value<=3,"Shell edit is outside the bounded thickness domain");
            var Shell=(IShellFeatureData)Definition;
            Check(Shell.AccessSelections(Document,null),"Access editable inward shell owner");
            bool Access=true;
            try {
                Shell.Thickness=Value*.001;
                bool Modified=Feature.ModifyDefinition(Definition,Document,null);
                Access=false;
                Check(Modified,"Modify typed inward shell owner");
            } finally { if(Access) Shell.ReleaseSelectionAccess(); }
        } else if(Definition is ISimpleHoleFeatureData2) {
            Check(FieldName=="diameter_mm" && Value>=4 && Value<=8,"Hole edit is outside the bounded diameter domain");
            var Hole=(ISimpleHoleFeatureData2)Definition;
            Check(Hole.AccessSelections(Document,null),"Access editable simple hole owner");
            bool Access=true;
            try {
                Hole.Diameter=Value*.001;
                bool Modified=Feature.ModifyDefinition(Definition,Document,null);
                Access=false;
                Check(Modified,"Modify typed simple hole owner");
            } finally { if(Access) Hole.ReleaseSelectionAccess(); }
        } else if(Definition is IChamferFeatureData2 && Feature.GetTypeName2()=="Chamfer") {
            Check(FieldName=="distance_mm" && Value>=.5 && Value<=5,"Chamfer edit is outside the bounded distance domain");
            var Chamfer=(IChamferFeatureData2)Definition;
            Check(Chamfer.AccessSelections(Document,null),"Access editable angle-distance chamfer owner");
            bool Access=true;
            try {
                Chamfer.SetEdgeChamferDistance(0,Value*.001);
                bool Modified=Feature.ModifyDefinition(Definition,Document,null);
                Access=false;
                Check(Modified,"Modify typed angle-distance chamfer owner");
            } finally { if(Access) Chamfer.ReleaseSelectionAccess(); }
        } else if(Definition is ISimpleFilletFeatureData2) {
            Check(FieldName=="radius_mm" && Value>=.5 && Value<=5,"Fillet edit is outside the bounded radius domain");
            var Fillet=(ISimpleFilletFeatureData2)Definition;
            Check(Fillet.AccessSelections(Document,null),"Access editable fillet owner");
            bool Access=true;
            try {
                Fillet.DefaultRadius=Value*.001;
                bool Modified=Feature.ModifyDefinition(Definition,Document,null);
                Access=false;
                Check(Modified,"Modify typed constant-radius fillet owner");
            } finally { if(Access) Fillet.ReleaseSelectionAccess(); }
        } else {
            var Dimension=Dimensions(Feature).Single(Found=>Found.Name==FieldName);
            Check(Dimension.DrivenState==2 && Dimension.SetSystemValue3(Value*(FieldName.EndsWith("_deg")?Math.PI/180:.001),1,null)==0,
                "Set owned recipe driving dimension");
        }
        Rebuild(Document);
        Check(Math.Abs(BindingValue(Feature,TextValue(Binding,"field"),FrameFlip)-Value)<1e-7,"Native edited property differs from requested value");
    }
}
