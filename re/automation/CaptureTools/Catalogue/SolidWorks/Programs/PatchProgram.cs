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
    void SquarePatchBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); IFeature Created=null;
        if(Method=="filled") {
            var Profile=ProgramProfile(Document,Row("kind","rectangle","support","plane","origin_mm",new[]{0.0,0.0,0.0},"width_mm",20,"height_mm",20),"XY","PatchProfile",false);
            Document.ClearSelection2(true); Check(Profile.Select2(false,1),"Select exact fill boundary sketch");
            Created=Document.FeatureManager.InsertFillSurface2(2,0,new object[]{Profile},new[]{0},null,null);
            Check(Created!=null && Created.GetTypeName2()=="FillRefSurface" && Created.GetDefinition() is IFillSurfaceFeatureData,"Create typed filled surface");
        } else {
            var P=new[]{new[]{0.0,0,0},new[]{.020,0,0},new[]{.020,.020,0},new[]{0.0,.020,0}};
            var Profiles=Enumerable.Range(0,4).Select(Index=>PatchLine(Document,"PatchLine"+(Index+1),Index<2?P[Index]:P[(Index+1)%4],Index<2?P[(Index+1)%4]:P[Index])).ToArray();
            int[] Order={0,2,1,3}; int[] Marks={8193,16385,8194,16386}; Document.ClearSelection2(true);
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            for(int Index=0;Index<Profiles.Length;Index++) {
                Check(Document.Extension.SelectByID2(Profiles[Order[Index]].Name,"SKETCH",0,0,0,Index!=0,Marks[Index],null,0),"Select exact boundary direction curve");
            }
            Check(Selection.GetSelectedObjectCount2(-1)==Profiles.Length && Enumerable.Range(0,Profiles.Length).All(Index=>Selection.GetSelectedObjectMark(Index+1)==Marks[Index]),"Boundary direction selection differs");
            // SOLIDWORKS faults on a boundary surface unless every curve and both curve sets carry net blend data first.
            for(short Direction=0;Direction<2;Direction++) { for(short Curve=0;Curve<2;Curve++) Document.FeatureManager.SetNetBlendCurveData(Direction,Curve,0,0,1,true);
                Document.FeatureManager.SetNetBlendDirectionData(Direction,(short)swBoundaryBossCurveInfluenceType_e.swBoundaryBossCurve_GlobalInfluence,0,false,false); }
            Created=Document.FeatureManager.InsertNetBlend2(2,2,2,false,1,false,false,false,true,false,0,0,false,0,false,false,0,false,0,false,false);
            Check(Created!=null && Created.GetDefinition() is IBoundaryBossFeatureData,"Create typed boundary surface");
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
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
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
            var Data=Owner.GetDefinition() as IBoundaryBossFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access boundary surface curves");
            try {
                var First=Array(Data.D1Curves); var Second=Array(Data.D2Curves);
                Func<object,int[]> Matches=Item=>Profiles.Select((Profile,Index)=>Math.Max(app.IsSame(Item,Profile),Math.Max(app.IsSame(Item,Sketches[Index]),app.IsSame(Item,Segments[Index][0])))).ToArray();
                Reading["patch_controls"]=Row("kind","boundary","d1_count",Data.GetCurvesCount(0),"d2_count",Data.GetCurvesCount(1),
                    "d1_equalities",First.Select(Matches).ToArray(),"d2_equalities",Second.Select(Matches).ToArray(),"thin",Data.IsThinFeature());
            } finally { Data.ReleaseSelectionAccess(); }
        }
        return Reading;
    }
}
