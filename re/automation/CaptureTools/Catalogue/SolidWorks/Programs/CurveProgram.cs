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
    static bool IsCurveProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="reference_curve";
    }
    static void CheckCurveCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe"); string Method=Recipe=="curve-helix"?"helix":Recipe=="curve-spiral"?"spiral":Recipe=="curve-xyz"?"xyz":"";
        string Pin=Method=="helix"?"6064e80c45afc9e84f11b9d65ceac5e3b44da5dcaf6cae66dc57f32afcbe6364":Method=="spiral"?"a9a31895b4135b69cb114090bfe51d505f2780ccf7afb3833bd071abb4acdcc3":"efc37ad0db29ef2ad35904b7ad3c4b510d63971ddfb90d38c89d3945ee310ac5";
        var Seed=Program["seed"] as Dictionary<string,object>;
        Check(Method!="" && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin
            && (Method=="helix" ? Seed!=null && Seed.Count==2 && TextValue(Seed,"kind")=="cylinder" && TextValue(Seed,"source_sha256")=="cedfbf9eabcac564ec8966a1c9cde50bb31b30e44eaa442e9c95ce7dbcebbcc1" : Program["seed"]==null)
            && Profile.Count==2 && TextValue(Profile,"kind")=="curve_source" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")=="reference_curve" && TextValue(Op,"method")==Method
            && TextValue(Op,"effect")==(Method=="helix"?"keeps":"none") && TextValue(Op,"feature_name")=="CurveFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid reference curve contract");
    }
    void CurveBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method");
        if(Method=="helix") ProgramSeed(Document,Row("kind","cylinder","diameter_mm",20,"height_mm",10),"XY");
        if(Method!="xyz") {
            var Profile=ProgramProfile(Document,Row("kind","circle","support",Method=="helix"?"seed_top_face":"plane",
                "origin_mm",new[]{0.0,0.0,Method=="helix"?10.0:0.0},"diameter_mm",Method=="helix"?20:10),"XY","CurveProfile",false);
            Document.ClearSelection2(true); Check(Profile.Select2(false,0),"Select reference curve circle");
            Document.InsertHelix(false,true,false,false,Method=="helix"?2:3,.010,Method=="helix"?.002:.005,Method=="helix"?5:3,0,0);
        } else {
            Document.InsertCurveFileBegin();
            Check(Document.InsertCurveFilePoint(0,0,0) && Document.InsertCurveFilePoint(.010,.005,.005)
                && Document.InsertCurveFilePoint(.020,0,.010) && Document.InsertCurveFileEnd(),"Create XYZ reference curve");
        }
        Rebuild(Document);
        var Added=Features(Document).Where(Feature=>Feature.GetTypeName2()==(Method=="xyz"?"CurveInFile":"Helix")).ToArray();
        Check(Added.Length==1 && Added[0].GetSpecificFeature2() is IReferenceCurve,"Create typed reference curve");
        Added[0].Name="CurveFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> CurveMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==(Method=="helix"?1:0) && Array(Part.GetBodies2(1,false)).Length==0,"Reference curve body census differs");
        Reading["surface_body_count"]=0; if(Solids.Length==1) Reading["result_body"]=MirrorBodyWitness(Solids[0],MirrorMass(Solids[0]));
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="CurveFeature"); var Ref=NativeCast<IReferenceCurve>(Owner.GetSpecificFeature2());
        var Edges=Array(Ref.GetSegments()).Cast<IEdge>().ToArray(); Check(Edges.Length>0 && Edges.Length==Ref.GetSegmentCount(),"Reference curve segment census differs");
        var Targets=new[]{new[]{0.0,0,0},new[]{.010,.005,.005},new[]{.020,0,.010}};
        Reading["curve_segments"]=Edges.Select(Edge=> {
            var Curve=NativeCast<ICurve>(Edge.GetCurve()); var Param=Edge.GetCurveParams3(); Check(Param!=null && Param.UMaxValue>Param.UMinValue,"Reference curve trim differs");
            return Row("length_mm",Curve.GetLength3(Param.UMinValue,Param.UMaxValue)*1000,
                "samples_mm",Enumerable.Range(0,161).Select(Index=>((double[])Curve.Evaluate2(Param.UMinValue+(Param.UMaxValue-Param.UMinValue)*Index/160.0,0)).Take(3).Select(Value=>Value*1000).ToArray()).ToArray(),
                "closest_mm",Targets.Select(Target=>((double[])Edge.GetClosestPointOn(Target[0],Target[1],Target[2])).Take(3).Select(Value=>Value*1000).ToArray()).ToArray());
        }).ToArray();
        if(Method=="xyz") {
            var Data=Owner.GetDefinition() as IFreePointCurveFeatureData; Check(Data!=null,"XYZ point definition missing");
            Reading["curve_controls"]=Row("point_count",Data.GetPointCount(),"points_m",Data.PointArray);
        } else {
            var Data=Owner.GetDefinition() as IHelixFeatureData; Check(Data!=null,"Helix definition missing");
            Reading["curve_controls"]=Row("defined_by",Data.DefinedBy,"height_m",Data.Height,"pitch_m",Data.Pitch,"revolutions",Data.Revolution,
                "start_angle",Data.StartingAngle,"reverse",Data.ReverseDirection,"clockwise",Data.Clockwise,"taper",Data.Taper,"variable_pitch",Data.VariablePitch);
            var Profile=Tree.Single(Feature=>Feature.Name=="CurveProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
            Reading["curve_profile"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"segments",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray());
        }
        return Reading;
    }
}
