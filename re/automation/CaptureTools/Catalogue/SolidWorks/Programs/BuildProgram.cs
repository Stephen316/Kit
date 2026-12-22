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
    IModelDoc2 BuildProgram(Dictionary<string,object> Program,string BasisName,bool Reverse)
    {
        if(IsReferenceProgram(Program)) return BuildReference(ReferenceProgramCase(Program));
        if(IsSketchProgram(Program)) return BuildVisiblePart(SketchPart=>SketchBuild(SketchPart,Program));
        if(IsSketchBlockProgram(Program)) return BuildVisiblePart(SketchPart=>SketchBlockBuild(SketchPart,Program));
        if(IsSquarePatchProgram(Program)) return BuildVisiblePart(Part=>SquarePatchBuild(Part,Program));
        if(IsLoftPairProgram(Program)) return BuildVisiblePart(Part=>LoftPairBuild(Part,Program));
        if(IsFeatureInsertProgram(Program) && UsesBoundarySelections(Program))
            return BuildVisiblePart(Part=>FeatureInsertBuild(Part,Program));
        var Document=(IModelDoc2)app.INewDocument2(template,0,0,0);
        Check(Document!=null,"Create typed recipe part");
        try {
            Units(Document,5);
            if(IsFeatureInsertProgram(Program)) { FeatureInsertBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsSheetFoldProgram(Program)) { SheetFoldBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsSheetFlatPatternProgram(Program)) { SheetFlatPatternBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsSheetEdgeFlangeProgram(Program)) { SheetEdgeFlangeBuild(Document); Rebuild(Document); return Document; }
            if(IsCircularLoftProgram(Program)) { CircularLoftBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsCurveProgram(Program)) { CurveBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsGuidedPatternProgram(Program)) { GuidedPatternBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsCutSweepProgram(Program)) { CutSweepBuild(Document); Rebuild(Document); return Document; }
            if(IsThinSweepProgram(Program)) { ThinSweepBuild(Document); Rebuild(Document); return Document; }
            if(IsSurfaceSweepProgram(Program)) { SurfaceSweepBuild(Document); Rebuild(Document); return Document; }
            if(IsBossSweepProgram(Program)) { BossSweepBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsRevolveSurfaceProgram(Program)) { RevolveSurfaceBuild(Document); Rebuild(Document); return Document; }
            if(IsExtrudeSurfaceProgram(Program)) { ExtrudeSurfaceBuild(Document); Rebuild(Document); return Document; }
            if(IsThickenSurfaceProgram(Program)) { ThickenSurfaceBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsExtendSurfaceProgram(Program)) { ExtendSurfaceBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsOffsetSurfaceProgram(Program)) { OffsetSurfaceBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsPlanarSurfaceProgram(Program)) { PlanarSurfaceBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsConvertFaceEdgesProgram(Program)) { ConvertFaceEdgesBuild(Document); Rebuild(Document); return Document; }
            if(IsMassReferenceProgram(Program)) { MassReferenceBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsFaceSketchProgram(Program)) { FaceSketchBuild(Document); Rebuild(Document); return Document; }
            if(IsSheetJogProgram(Program)) { SheetJogBuild(Document); Rebuild(Document); return Document; }
            if(IsSheetSketchedBendProgram(Program)) { SheetSketchedBendBuild(Document); Rebuild(Document); return Document; }
            if(IsSheetBreakCornerProgram(Program)) { SheetBreakCornerBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsSheetCrossBreakProgram(Program)) { SheetCrossBreakBuild(Document); Rebuild(Document); return Document; }
            if(IsSheetConvertProgram(Program)) { SheetConvertBuild(Document); Rebuild(Document); return Document; }
            if(IsSheetTabProgram(Program)) { SheetTabBuild(Document); Rebuild(Document); return Document; }
            if(IsSheetParametersProgram(Program)) { SheetParametersBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsSheetBaseProgram(Program)) { SheetBaseBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsFaceDeleteProgram(Program)) { FaceDeleteBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsFaceEditProgram(Program)) { FaceEditBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsFeaturePatternProgram(Program)) { FeaturePatternBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsFixedFilletProgram(Program)) { FixedFilletBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsFixedChamferProgram(Program)) { FixedChamferBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsBodyOpsProgram(Program)) { BodyOpsBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsCombineProgram(Program)) { CombineBuild(Document,Program); Rebuild(Document); return Document; }
            if(IsRelationProgram(Program)) { RelationBuild(Document,Program); Rebuild(Document); return Document; }
            var Operation=MapValue(Program["operation"]);
            bool Revolving=TextValue(Operation,"kind")=="revolve";
            if(Program["seed"]!=null) ProgramSeed(Document,MapValue(Program["seed"]),Revolving?"XY":BasisName);
            if(TextValue(Operation,"kind")=="fillet") {
                FilletProgram(Document,Program);
                Rebuild(Document);
                return Document;
            }
            if(TextValue(Operation,"kind")=="mirror_body") {
                MirrorProgram(Document,Program);
                Rebuild(Document);
                return Document;
            }
            if(TextValue(Operation,"kind")=="draft_neutral") {
                DraftProgram(Document,Program);
                Rebuild(Document);
                return Document;
            }
            if(TextValue(Operation,"kind")=="scale_body") {
                ScaleProgram(Document,Program);
                Rebuild(Document);
                return Document;
            }
            if(TextValue(Operation,"kind")=="move_body") {
                MoveProgram(Document,Program);
                Rebuild(Document);
                return Document;
            }
            if(TextValue(Operation,"kind")=="shell") {
                ShellProgram(Document,Program);
                Rebuild(Document);
                return Document;
            }
            if(TextValue(Operation,"kind")=="simple_hole") {
                HoleProgram(Document,Program);
                Rebuild(Document);
                return Document;
            }
            if(TextValue(Operation,"kind")=="chamfer") {
                ChamferProgram(Document,Program);
                Rebuild(Document);
                return Document;
            }
            var Profile=ProgramProfile(Document,MapValue(Program["profile"]),BasisName,"RecipeProfile",Revolving);
            if(Revolving) RevolveProgram(Document,Profile,Operation,Reverse);
            else ExtrudeProgram(Document,Profile,Operation,BasisName,Reverse);
            Rebuild(Document);
            return Document;
        } catch(Exception failure) { CloseAfterFailure(Document,failure); throw; }
    }

    void WithVisiblePartContext(Action<IFrame> Action)
    {
        const int Part=(int)swDocumentTypes_e.swDocPART;
        bool ApplicationVisible=app.Visible;
        bool PartVisible=app.GetDocumentVisible(Part);
        bool Background=app.UserControlBackground;
        bool UserControl=app.UserControl;
        var Frame=app.Frame() as IFrame;
        Check(Frame!=null,"Visible part operation requires a main application frame");
        bool KeepInvisible=Frame.KeepInvisible;
        int FrameState=app.FrameState;
        try {
            Frame.KeepInvisible=false;
            app.UserControlBackground=false;
            app.UserControl=true;
            app.Visible=true;
            if(app.FrameState==(int)swWindowState_e.swWindowMinimized)
                app.FrameState=(int)swWindowState_e.swWindowNormal;
            app.DocumentVisible(true,Part);
            Action(Frame);
        } finally {
            try { app.DocumentVisible(PartVisible,Part); }
            finally {
                try {
                    if(app.FrameState!=FrameState) app.FrameState=FrameState;
                    if(app.UserControl!=UserControl) app.UserControl=UserControl;
                    if(app.UserControlBackground!=Background) app.UserControlBackground=Background;
                    if(app.Visible!=ApplicationVisible) app.Visible=ApplicationVisible;
                } finally { Frame.KeepInvisible=KeepInvisible; }
            }
        }
        bool RestoredVisible=app.Visible;
        bool RestoredPartVisible=app.GetDocumentVisible(Part);
        bool RestoredBackground=app.UserControlBackground;
        bool RestoredUserControl=app.UserControl;
        bool RestoredKeepInvisible=Frame.KeepInvisible;
        Check(RestoredVisible==ApplicationVisible && RestoredPartVisible==PartVisible
            && RestoredBackground==Background && RestoredUserControl==UserControl
            && RestoredKeepInvisible==KeepInvisible,
            "Restore part operation visibility and background lifetime: visible="+RestoredVisible+" expected="+ApplicationVisible
            +" part_visible="+RestoredPartVisible+" expected="+PartVisible
            +" background="+RestoredBackground+" expected="+Background
            +" user_control="+RestoredUserControl+" expected="+UserControl
            +" keep_invisible="+RestoredKeepInvisible+" expected="+KeepInvisible);
    }

    IModelDoc2 BuildVisiblePart(Action<IModelDoc2> Build)
    {
        bool HideAfterBuild=!app.Visible || !app.GetDocumentVisible((int)swDocumentTypes_e.swDocPART);
        IModelDoc2 Document=null;
        try {
            WithVisiblePartContext(Frame=> {
                try {
                    Document=app.INewDocument2(template,0,0,0);
                    Check(Document!=null,"Create typed visible part");
                    ActivateVisiblePartModelWindow(Frame,Document);
                    Check(app.UserControl && !Frame.KeepInvisible && app.Visible && Document.Visible
                        && Object.ReferenceEquals(app.IActiveDoc2,Document),
                        "Selection-driven authoring requires a foreground active part created with a graphics window");
                    Units(Document,5);
                    Build(Document);
                    Rebuild(Document);
                } finally {
                    if(Document!=null && HideAfterBuild) {
                        Document.Visible=false;
                        Check(!Document.Visible,"Restore hidden part document after authoring");
                    }
                }
            });
            return Document;
        } catch(Exception failure) {
            if(Document!=null) CloseAfterFailure(Document,failure);
            throw;
        }
    }

    void ActivateVisiblePartModelWindow(IFrame Frame,IModelDoc2 Document)
    {
        Check(Object.ReferenceEquals(app.IActiveDoc2,Document),"Part model window requires the active document");
        var Windows=Array(Frame.ModelWindows).OfType<ModelWindow>()
            .Where(Window=>Object.ReferenceEquals(Window.ModelDoc,Document)).ToArray();
        if(Windows.Length==0) {
            app.CreateNewWindow();
            Windows=Array(Frame.ModelWindows).OfType<ModelWindow>()
                .Where(Window=>Object.ReferenceEquals(Window.ModelDoc,Document)).ToArray();
        }
        Check(Windows.Length!=0,"No client model window for the active part document");
        Frame.ShowModelWindow(Windows[0]);
        Windows[0].Activate();
        var View=Document.IActiveView;
        Check(View!=null,"Activated part model window has no view");
        if(View.FrameState==(int)swWindowState_e.swWindowMinimized)
            View.FrameState=(int)swWindowState_e.swWindowNormal;
        View.Activate();
        View.GraphicsRedraw(null);
        Check(Object.ReferenceEquals(app.IActiveDoc2,Document) && View.GetViewHWndx64()!=0
            && app.FrameState!=(int)swWindowState_e.swWindowMinimized
            && View.FrameState!=(int)swWindowState_e.swWindowMinimized,
            "Part client window is not active and drawable: frame_state="+app.FrameState
            +" view_frame_state="+View.FrameState+" view_handle="+View.GetViewHWndx64());
    }

    void ProgramSeed(IModelDoc2 Document,Dictionary<string,object> Seed,string BasisName)
    {
        string Kind=TextValue(Seed,"kind");
        var Profile=Row("support","plane","origin_mm",new[]{0,0,0});
        if(Kind=="block") {
            Profile["kind"]="rectangle";
            Profile["width_mm"]=Seed["width_mm"];
            Profile["height_mm"]=Seed["depth_mm"];
        } else {
            Check(Kind=="cylinder","Unsupported typed recipe seed");
            Profile["kind"]="circle";
            Profile["diameter_mm"]=Seed["diameter_mm"];
        }
        var Sketch=ProgramProfile(Document,Profile,BasisName,"SeedProfile",false);
        Extrusion(Document,Sketch,"SeedFeature",IsFrameFlip((ISketch)Sketch.GetSpecificFeature2(),BasisName),Millimetres(Seed,"height_mm"),false,false);
        Rebuild(Document);
    }

    void ExtrudeProgram(IModelDoc2 Document,IFeature Profile,Dictionary<string,object> Operation,string BasisName,bool Reverse)
    {
        var Start=MapValue(Operation["start"]);
        bool FrameFlip=IsFrameFlip((ISketch)Profile.GetSpecificFeature2(),BasisName);
        var End=MapValue(Operation["end"]);
        string EndKind=TextValue(End,"kind");
        Reverse=Reverse^(FrameFlip && EndKind!="midplane");
        int EndCode=EndKind=="midplane"?6:EndKind=="up_to_plane"?4:0;
        IFeature EndPlane=null;
        if(EndKind=="up_to_plane") {
            Document.ClearSelection2(true);
            string PlaneName=BasisName=="YZ"?"Right Plane":BasisName=="XZ"?"Top Plane":"Front Plane";
            Check(Document.Extension.SelectByID2(PlaneName,"PLANE",0,0,0,false,0,null,0),"Select end plane support");
            var SeedSketch=(ISketch)Features(Document).Single(Found=>Found.Name=="SeedProfile").GetSpecificFeature2();
            EndPlane=Document.FeatureManager.InsertRefPlane(8|(IsFrameFlip(SeedSketch,BasisName)?256:0),Millimetres(End,"target_z_mm"),0,0,0,0) as IFeature;
            Check(EndPlane!=null,"Create live extrusion end plane");
            EndPlane.Name="EndPlane";
            FeatureDimension(EndPlane,"target_z_mm",Millimetres(End,"target_z_mm"));
        }
        Document.ClearSelection2(true);
        Check(Profile.Select2(false,0),"Select typed extrusion profile");
        if(EndPlane!=null) Check(EndPlane.Select2(true,1),"Select live extrusion end reference");
        bool Single=EndKind!="two_direction", Merge=TextValue(Operation,"effect")=="join";
        int StartCode=TextValue(Start,"kind")=="offset"?3:0;
        double FirstDepth=Millimetres(End,"depth1_mm"), SecondDepth=Millimetres(End,"depth2_mm");
        double Offset=Millimetres(Start,"offset_mm");
        bool FlipOffset=Convert.ToBoolean(Start["reverse"])^FrameFlip;
        Check(TextValue(Operation,"effect")!="cut","Typed extrusion cuts require a separate supported operation");
        IFeature Feature;
        if(Operation["thin"]!=null) {
            var Thin=MapValue(Operation["thin"]);
            int ThinCode=FrameFlip?0:1;
            if(TextValue(Thin,"side")=="midplane") ThinCode=2;
            Feature=Document.FeatureManager.FeatureExtrusionThin2(Single,false,Reverse,EndCode,0,FirstDepth,SecondDepth,
                false,false,false,false,0,0,false,false,false,false,Merge,Millimetres(Thin,"thickness_mm"),0,0,ThinCode,0,false,0,true,true,StartCode,Offset,FlipOffset);
        } else Feature=Document.FeatureManager.FeatureExtrusion3(Single,false,Reverse,EndCode,0,FirstDepth,SecondDepth,
            false,false,false,false,0,0,false,false,false,false,Merge,true,true,StartCode,Offset,FlipOffset);
        Check(Feature!=null,"Create typed extrusion");
        Feature.Name=TextValue(Operation,"feature_name");
    }
}
