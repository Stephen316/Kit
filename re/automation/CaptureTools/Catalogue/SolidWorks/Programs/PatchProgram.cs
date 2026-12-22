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
    static bool IsSquarePatchProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="square_patch";
    }
    static void CheckSquarePatchCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe"); string Method=Recipe=="surface-filled"?"filled":Recipe=="boundary-surface"?"boundary":"";
        string Pin=Method=="filled"?"4c86c2a01174737551a8feeb4cacf7b7fb67af56fb388f52fdfa4078acb4a1ff":"318aa7391a3761cdf311846c97173e6a5d5f2f3cdb2b7bf6f5ab2249a8cd6599";
        Check(Method!="" && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin && Program["seed"]==null
            && Profile.Count==2 && TextValue(Profile,"kind")=="patch_square" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")=="square_patch" && TextValue(Op,"method")==Method
            && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="PatchFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid square patch contract");
    }
    IFeature PatchLine(IModelDoc2 Document,string Name,double[] A,double[] B)
    {
        var Sketch=BeginSketch(Document,"XY",null); var Start=Transform(A,Sketch.ModelToSketchTransform); var End=Transform(B,Sketch.ModelToSketchTransform);
        bool Prior=Document.SketchManager.AddToDB; ISketchSegment Segment;
        try { Document.SketchManager.AddToDB=true; Segment=Document.SketchManager.CreateLine(Start[0],Start[1],0,End[0],End[1],0); }
        finally { Document.SketchManager.AddToDB=Prior; }
        Check(Segment!=null,"Create patch source line");
        var Line=SketchInterface<ISketchLine>(Segment);
        FixSegment(Document,Line);
        return EndSketch(Document,Sketch,Name);
    }
    IFeature FilledPatchProfile(IModelDoc2 Document)
    {
        var Sketch=BeginSketch(Document,"XY",null); var Manager=Document.SketchManager;
        var WorldPoints=new[]{World("XY",0,0,0),World("XY",.020,0,0),World("XY",.020,.020,0),World("XY",0,.020,0)};
        var Points=WorldPoints.Select(Point=>Transform(Point,Sketch.ModelToSketchTransform)).ToArray();
        Check(!Manager.AddToDB && Points.All(Point=>Math.Abs(Point[2])<1e-10),"Patch requires normal inference mode and an XY sketch");
        var Edges=new ISketchSegment[4];
        for(int Index=0;Index<4;Index++) {
            var Start=Points[Index]; var End=Points[(Index+1)%4];
            Edges[Index]=ExactLine(Document,Start[0],Start[1],End[0],End[1]);
            Check(Edges[Index]!=null,"Create independent patch line");
        }
        var Lines=Edges.Select(Edge=>SketchInterface<ISketchLine>(Edge)).ToArray();
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        for(int Index=0;Index<4;Index++) {
            var A=Lines[Index].IGetEndPoint2(); var B=Lines[(Index+1)%4].IGetStartPoint2();
            if(app.IsSame(A,B)==1) continue;
            Document.ClearSelection2(true); Select(A); Select(B,true);
            Check(Selection.GetSelectedObjectCount2(-1)==2 && app.IsSame(Selection.GetSelectedObject6(1,-1),A)==1
                && app.IsSame(Selection.GetSelectedObject6(2,-1),B)==1,"Select distinct patch corner points");
            Document.SketchAddConstraints("sgCOINCIDENT");
        }
        for(int Index=0;Index<4;Index++) {
            var Start=V(Lines[Index].IGetStartPoint2()); var End=V(Lines[Index].IGetEndPoint2());
            double Dx=Math.Abs(End[0]-Start[0]), Dy=Math.Abs(End[1]-Start[1]);
            Check((Dx<1e-10 && Math.Abs(Dy-.020)<1e-10) || (Dy<1e-10 && Math.Abs(Dx-.020)<1e-10),"Patch edge must align with sketch axes");
            SketchRelation(Document,Dx>Dy?"sgHORIZONTAL":"sgVERTICAL",Edges[Index]);
        }
        var Anchor=Lines[0].IGetStartPoint2();
        Document.ClearSelection2(true); Origin(Document); Select(Anchor,true);
        Check(Selection.GetSelectedObjectCount2(-1)==2 && app.IsSame(Selection.GetSelectedObject6(2,-1),Anchor)==1,"Select patch anchor and origin");
        Document.SketchAddConstraints("sgCOINCIDENT");
        var Width=EdgeDimension(Document,Edges[0],"width_mm",.020);
        var Height=EdgeDimension(Document,Edges[3],"height_mm",.020);
        Check(Width.DrivenState==(int)swDimensionDrivenState_e.swDimensionDriving && Height.DrivenState==(int)swDimensionDrivenState_e.swDimensionDriving
            && Math.Abs(Width.SystemValue-.020)<1e-8 && Math.Abs(Height.SystemValue-.020)<1e-8,"Patch dimensions must remain independent driving values");
        Check((swConstrainedStatus_e)Sketch.GetConstrainedStatus()==swConstrainedStatus_e.swFullyConstrained,"Patch profile must be fully constrained before finalization");
        var Inverse=Sketch.ModelToSketchTransform.IInverse();
        for(int Index=0;Index<4;Index++)
            Check(ReferenceNear(Transform(V(Lines[Index].IGetStartPoint2()),Inverse),WorldPoints[Index])
                && ReferenceNear(Transform(V(Lines[Index].IGetEndPoint2()),Inverse),WorldPoints[(Index+1)%4]),"Solved patch edge moved");
        return EndSketch(Document,Sketch,"PatchProfile");
    }
    void SquarePatchBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); IFeature Created=null;
        if(Method=="filled") {
            var Profile=FilledPatchProfile(Document);
            Document.ClearSelection2(true); Check(Profile.Select2(false,1),"Select exact fill boundary sketch");
            Created=Document.FeatureManager.InsertFillSurface2(2,0,new object[]{Profile},new[]{0},null,null);
            Check(Created!=null && Created.GetTypeName2()=="FillRefSurface" && Created.GetDefinition() is IFillSurfaceFeatureData,"Create typed filled surface");
        } else {
            var P=new[]{new[]{0.0,0,0},new[]{.020,0,0},new[]{.020,.020,0},new[]{0.0,.020,0}};
            var Profiles=Enumerable.Range(0,4).Select(Index=>PatchLine(Document,"PatchLine"+(Index+1),Index<2?P[Index]:P[(Index+1)%4],Index<2?P[(Index+1)%4]:P[Index])).ToArray();
            var Directions=new[]{new[]{Profiles[0],Profiles[2]},new[]{Profiles[1],Profiles[3]}};
            Created=InsertBoundary(Document,2,Directions,TextValue(MapValue(Program["operation"]),"feature_name"),"Create typed boundary surface");
        }
        Created.Name="PatchFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> SquarePatchMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)); var Sheets=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==0 && Sheets.Length==1,"Square patch requires one surface body"); Reading["surface_body_count"]=1;
        var Body=Sheets[0]; var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); Check(Faces.Length==1,"Square patch must have one face");
        var Face=Faces[0]; var Surface=NativeCast<ISurface>(Face.GetSurface()); Check(Surface.IsPlane(),"Square patch face is not planar");
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Error!=0 && Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="PatchFeature");
        Reading["patch_geometry"]=Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"area_mm2",Face.GetArea()*1e6,
            "normal",Face.Normal,"plane_params_m",Surface.PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Owner),
            "edges",Array(Body.GetEdges()).Cast<IEdge>().Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),"coedge_count",Array(Edge.GetCoEdges()).Length)).ToArray());
        var Profiles=(Method=="filled"?new[]{"PatchProfile"}:new[]{"PatchLine1","PatchLine2","PatchLine3","PatchLine4"}).Select(Name=>Tree.Single(Item=>Item.Name==Name)).ToArray();
        var Sketches=Profiles.Select(Profile=>NativeCast<ISketch>(Profile.GetSpecificFeature2())).ToArray();
        var Segments=Sketches.Select(Sketch=>Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray()).ToArray();
        Reading["patch_profiles"]=Sketches.Select((Sketch,Index)=>Row("fully_defined",Sketch.GetConstrainedStatus()==3,"segments",Segments[Index].Select(RelationEntity).ToArray())).ToArray();
        if(Method=="filled") {
            var Data=Owner.GetDefinition() as IFillSurfaceFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access fill boundary");
            try {
                object Types; var Sources=Array(Data.GetPatchBoundary(out Types));
                Reading["patch_controls"]=Row("kind","filled","source_count",Data.GetPatchBoundaryCount(),"source_equalities",Sources.Select(Item=>new[]{app.IsSame(Item,Profiles[0]),app.IsSame(Item,Sketches[0])}).ToArray(),
                    "contacts",Sources.Select(Data.GetCurvatureControl).ToArray(),"constraint_count",Data.GetConstraintCurvesCount(),"merge",Data.Merge,"form_solid",Data.TryToFormSolid);
            } finally { Data.ReleaseSelectionAccess(); }
        } else {
            var ProfileIdentities=CaptureBoundaryProfileIdentities(Document,Profiles);
            var Attempts=new List<string>();
            var Data=BoundaryDefinition(Document,ref Owner,"Measure boundary surface curves",AllowUnavailable:true,Diagnostics:Attempts);
            if(Data==null) {
                Reading["patch_controls"]=Row("kind","boundary","definition_available",false,"definition_attempts",Attempts.ToArray());
                return Reading;
            }
            Reading["boundary_profile_dependencies"]=MeasureBoundaryProfileDependencies(Document,Owner,ProfileIdentities,Attempts);
            int FirstCount,SecondCount;
            bool Thin;
            int[][] First,Second;
            Document.ClearSelection2(true); Check(Data.AccessSelections(Document,null),"Access first boundary surface direction");
            try {
                FirstCount=Data.GetCurvesCount(0); SecondCount=Data.GetCurvesCount(1); Thin=Data.IsThinFeature();
                First=BoundaryDirectionEqualities(Document,Data,0,ProfileIdentities);
            } finally { Data.ReleaseSelectionAccess(); }
            Document.ClearSelection2(true); Check(Data.AccessSelections(Document,null),"Access second boundary surface direction");
            try {
                Check(Data.GetCurvesCount(0)==FirstCount && Data.GetCurvesCount(1)==SecondCount && Data.IsThinFeature()==Thin,
                    "Boundary surface controls changed between direction reads");
                Second=BoundaryDirectionEqualities(Document,Data,1,ProfileIdentities);
            } finally { Data.ReleaseSelectionAccess(); }
            Reading["patch_controls"]=Row("kind","boundary","d1_count",FirstCount,"d2_count",SecondCount,
                "d1_equalities",First,"d2_equalities",Second,"thin",Thin);
        }
        return Reading;
    }
}
