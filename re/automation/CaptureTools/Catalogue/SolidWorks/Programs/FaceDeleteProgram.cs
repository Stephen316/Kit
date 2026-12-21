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
    static bool IsFaceDeleteProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="face_delete";
    }
    static void CheckFaceDeleteCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); string Recipe=TextValue(Case,"recipe"); bool Delete=Recipe=="delete-face", Patch=Recipe=="delete-patch-face";
        Check(Delete || Patch || Recipe=="delete-fill-face","Unsupported face delete recipe");
        string Pin=Patch?"3399e14860b56645977bef4cc8c90594c64ec07ea171d41f97d96f16b3c0b2e5":Delete?"5e7d6f279876b6804d0d0443a28eeb8fc4572e8a5f139a701989c76c6ba7d981":"21089425e9b1c5779c2924592d9517381d646ad85fab9d144cef0d46d0ab757a";
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin
            && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"
            && Profile.Count==2 && TextValue(Profile,"kind")=="face_seed" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")=="face_delete" && TextValue(Op,"mode")== (Delete?"delete":Patch?"patch":"fill")
            && TextValue(Op,"effect")== (Delete?"removes":"keeps") && TextValue(Op,"feature_name")=="RecipeFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0
            && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid face delete contract");
    }
    void FaceDeleteBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        string Method=TextValue(MapValue(Program["operation"]),"mode"); IFace2 Face;
        if(Method=="patch") {
            var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
            var Edge=FilletSelection(Array(Body.GetEdges()).Cast<IEdge>(),Row("width_mm",40,"depth_mm",20,"height_mm",10));
            Document.ClearSelection2(true); Check(NativeCast<IEntity>(Edge).Select4(false,null),"Select written chamfer edge");
            var Chamfer=InsertDirectChamfer(Document,swChamferType_e.swChamferDistanceDistance,.002,.002);
            Chamfer.Name="PatchChamfer"; Document.ClearSelection2(true); Rebuild(Document);
            Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
            var Matches=Array(Body.GetFaces()).Cast<IFace2>().Where(Item=> {
                var N=Item.Normal as double[]; return N!=null && N.Length==3 && Math.Abs(N[0]-1/Math.Sqrt(2))<1e-8 && Math.Abs(N[1]-1/Math.Sqrt(2))<1e-8 && Math.Abs(N[2])<1e-8;
            }).ToArray();
            Check(Matches.Length==1,"Select unique written chamfer face"); Face=Matches[0];
        } else Face=ReferenceFace(Document,new[]{0.0,0,1});
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        Document.ClearSelection2(true); Check(NativeCast<IEntity>(Face).Select4(false,null),"Select exact face for deletion");
        int Mode=(int)(Method=="delete"?swFaceDeleteOption_e.swFaceDelete_Default:
            Method=="patch"?swFaceDeleteOption_e.swFaceDelete_Patch:swFaceDeleteOption_e.swFaceDelete_Fill);
        bool Inserted=Document.Extension.InsertDeleteFace(Mode);
        var Created=Features(Document).Where(Feature=>!Before.Contains(Feature.Name) && Feature.GetTypeName2()=="DelFace").ToArray();
        Check(Inserted && Created.Length==1 && Created[0].GetDefinition() is IDeleteFaceFeatureData,"Create native delete face mode "+Mode+" via InsertDeleteFace returned "+Inserted+" created "+Created.Length);
        Created[0].Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
        if(FaceDeleteOptions(Document,Created[0])==Mode) return;
        EditDefinition<IDeleteFaceFeatureData>(Document,Created[0],"Modify delete face definition",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{
                var faces=Array(Data.GetDeletedFaces());
                Check(faces.Length==1,"Read delete face sources: expected 1, got "+faces.Length+", reported "+Data.GetDeletedFacesCount()+", option "+Data.Options);
                Data.Options=Mode;
            },Data=>new object[]{Data.Options,Data.GetDeletedFacesCount()},new object[]{Mode,1},
            editDriver:()=>EditSelectedDeleteFaces(Document,Created[0],Mode));
    }
    void EditSelectedDeleteFaces(IModelDoc2 Document,IFeature Feature,int Mode)
    {
        var Data=NativeCast<IDeleteFaceFeatureData>(Feature.GetDefinition());
        Check(Data.AccessSelections(Document,null),"Access delete face sources for EditDeleteFace");
        try {
            var Faces=Array(Data.GetDeletedFaces()).Cast<IFace2>().ToArray();
            Check(Faces.Length>0 && Faces.Length==Data.GetDeletedFacesCount(),"Read delete face sources for EditDeleteFace");
            Document.ClearSelection2(true);
            Check(Feature.Select2(false,0),"Select existing delete face feature for EditDeleteFace");
            foreach(var Face in Faces)
                Check(NativeCast<IEntity>(Face).Select4(true,null),"Select original source for EditDeleteFace");
            int Refill=Mode==(int)swFaceDeleteOption_e.swFaceDelete_Default?0:1;
            Check(Document.FeatureManager.EditDeleteFace(Refill),"EditDeleteFace rejected refill "+Refill+" for mode "+Mode);
        } finally {
            try { Data.ReleaseSelectionAccess(); }
            finally { Document.ClearSelection2(true); }
        }
        Rebuild(Document);
    }
    int FaceDeleteOptions(IModelDoc2 Document,IFeature Feature)
    {
        var Data=Feature.GetDefinition() as IDeleteFaceFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access delete face option readback");
        try { return Data.Options; }
        finally { Data.ReleaseSelectionAccess(); }
    }
    Dictionary<string,object> FaceDeleteMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); var Surfaces=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        bool Delete=TextValue(MapValue(Program["operation"]),"mode")=="delete";
        Check(Solids.Length==(Delete?0:1) && Surfaces.Length==(Delete?1:0),"Face delete body kind differs");
        var Body=Delete?Surfaces[0]:Solids[0]; var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); var Edges=Array(Body.GetEdges()).Cast<IEdge>().ToArray();
        Reading["surface_body_count"]=Surfaces.Length;
        Reading["face_result"]=Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"edge_count",Edges.Length,
            "boundary_edge_count",Edges.Count(Edge=>Array(Edge.GetCoEdges()).Length==1),
            "face_normals",Faces.Select(Face=>Face.Normal).ToArray(),"surface_area_mm2",Faces.Sum(Face=>Face.GetArea())*1e6,
            "solid",Delete?null:MirrorBodyWitness(Body,MirrorMass(Body)));
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature"); var Seed=Tree.Single(Feature=>Feature.Name==(TextValue(MapValue(Program["operation"]),"mode")=="patch"?"PatchChamfer":"SeedFeature"));
        var Data=Owner.GetDefinition() as IDeleteFaceFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access delete face source");
        try {
            var Sources=Array(Data.GetDeletedFaces()).Cast<IFace2>().ToArray(); Check(Sources.Length==Data.GetDeletedFacesCount(),"Delete face source count differs");
            Reading["face_delete"]=Row("options",Data.Options,"sources",Sources.Select(Face=>Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,
                "plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Seed))).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        if(TextValue(MapValue(Program["operation"]),"mode")=="patch") {
            var Chamfer=Seed.GetDefinition() as IChamferFeatureData2;
            Check(Chamfer!=null,"Read written chamfer feature"); Reading["patch_chamfer"]=ChamferReading(Document,Chamfer);
        }
        return Reading;
    }
}
