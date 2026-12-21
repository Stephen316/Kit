// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using SolidWorks.Interop.swconst;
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
        string Recipe=TextValue(Case,"recipe"); string Method=Recipe=="curve-helix"?"helix":Recipe=="curve-spiral"?"spiral":Recipe=="curve-xyz"?"xyz":Recipe=="curve-composite"?"composite":Recipe=="curve-ref-points"?"ref-points":"";
        string Pin=Method=="helix"?"6064e80c45afc9e84f11b9d65ceac5e3b44da5dcaf6cae66dc57f32afcbe6364":Method=="spiral"?"a9a31895b4135b69cb114090bfe51d505f2780ccf7afb3833bd071abb4acdcc3":Method=="xyz"?"efc37ad0db29ef2ad35904b7ad3c4b510d63971ddfb90d38c89d3945ee310ac5":Method=="composite"?"65fb548b9d823afd3e0985ddabf0331ca82c596587aa23a22150b9df409a7b5b":"7d08ba944b6de7e0cc0649529d7b296a173587c7d56af90b1fcb35ebce9fe3bd";
        var Seed=Program["seed"] as Dictionary<string,object>;
        Check(Method!="" && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin
            && (Method=="helix" ? Seed!=null && Seed.Count==2 && TextValue(Seed,"kind")=="cylinder" && TextValue(Seed,"source_sha256")=="cedfbf9eabcac564ec8966a1c9cde50bb31b30e44eaa442e9c95ce7dbcebbcc1" : Method=="composite" || Method=="ref-points" ? Seed!=null && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd" : Program["seed"]==null)
            && Profile.Count==2 && TextValue(Profile,"kind")=="curve_source" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")=="reference_curve" && TextValue(Op,"method")==Method
            && TextValue(Op,"effect")==(Method=="helix" || Method=="composite" || Method=="ref-points"?"keeps":"none") && TextValue(Op,"feature_name")=="CurveFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid reference curve contract");
    }
    void CurveBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method");
        if(Method=="helix") ProgramSeed(Document,Row("kind","cylinder","diameter_mm",20,"height_mm",10),"XY");
        if(Method=="composite" || Method=="ref-points") {
            ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
            Document.ClearSelection2(true);
            if(Method=="composite") {
                var Edges=CurveSourceEdges(Document);
                for(int Index=0;Index<Edges.Length;Index++) ReferenceSelect(Document,Edges[Index],Index!=0,1);
                Check(Document.InsertCompositeCurve(),"Create composite reference curve");
            } else {
                var Points=CurveSourcePoints(Document);
                for(int Index=0;Index<Points.Length;Index++) ReferenceSelect(Document,Points[Index],Index!=0,1);
                Document.Insert3DSplineCurve(false);
            }
        } else if(Method!="xyz") {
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
        var Added=Features(Document).Where(Feature=>Feature.GetTypeName2()==(Method=="xyz"?"CurveInFile":Method=="composite"?"CompositeCurve":Method=="ref-points"?"3DSplineCurve":"Helix")).ToArray();
        Check(Added.Length==1,"Create reference curve");
        Added[0].Name="CurveFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    IEdge[] CurveSourceEdges(IModelDoc2 Document)
    {
        return new[]{ReferenceEdge(Document,new[]{0.0,0.0,.010},new[]{.040,0.0,.010}),
            ReferenceEdge(Document,new[]{.040,0.0,.010},new[]{.040,.020,.010}),
            ReferenceEdge(Document,new[]{.040,.020,.010},new[]{0.0,.020,.010})};
    }
    IVertex[] CurveSourcePoints(IModelDoc2 Document)
    {
        return new[]{ReferenceVertex(Document,0,0,.010),ReferenceVertex(Document,.040,.020,.010)};
    }
    static string CurveValueKind(object Value)
    {
        if(Value==null) return "null";
        var Types=new List<string>();
        if(Value is IReferenceCurve) Types.Add("IReferenceCurve");
        if(Value is IEdge) Types.Add("IEdge");
        if(Value is ICurve) Types.Add("ICurve");
        if(Value is IBody2) Types.Add("IBody2");
        if(Value is ISketchSegment) Types.Add("ISketchSegment");
        if(Value is ICompositeCurveFeatureData) Types.Add("ICompositeCurveFeatureData");
        if(Value is IHelixFeatureData) Types.Add("IHelixFeatureData");
        if(Value is ICurveDrivenPatternFeatureData) Types.Add("ICurveDrivenPatternFeatureData");
        if(Value is IReferencePointCurveFeatureData) Types.Add("IReferencePointCurveFeatureData");
        if(Value is IFreePointCurveFeatureData) Types.Add("IFreePointCurveFeatureData");
        return Value.GetType().FullName+(Types.Count==0?"":" ["+string.Join(", ",Types)+"]");
    }
    static bool CurveReadFailure(Exception Error)
    {
        return Error is COMException || Error is InvalidCastException || Error is InvalidOperationException || Error is NotSupportedException;
    }
    static object CurveRead(List<string> Seen,string Route,Func<object> Read,List<string> Routes=null,string Key=null)
    {
        try {
            var Value=Read();
            Seen.Add(Route+" returned "+(Value is int?Value.ToString():CurveValueKind(Value)));
            if(Routes!=null) Routes.Add(Key+"="+(Value==null?"null":Value is int
                ?((int)Value).ToString(CultureInfo.InvariantCulture):"obj"));
            return Value;
        } catch(Exception Error) {
            if(!CurveReadFailure(Error)) throw;
            if(Routes!=null) Routes.Add(Key+"=!"+Error.HResult.ToString("X8"));
            Seen.Add(Route+" failed ("+Error.GetType().Name+" 0x"+Error.HResult.ToString("X8")+"): "+Error.Message);
            return null;
        }
    }
    static object[] CurveWalk(int Count,Func<object> First,Func<object> Next)
    {
        Check(Count>0,"A positive segment count is required for iteration");
        var Items=new List<object>();
        for(var Item=First();Item!=null;Item=Next()) {
            Items.Add(Item);
            if(Items.Count>Count) break;
        }
        return Items.ToArray();
    }
    static object[] CurveBodyEdges(object Raw,List<string> Seen,List<string> Routes,string Key)
    {
        var Body=Raw as IBody2;
        Check(Body!=null,"No feature body");
        int Kind=Body.GetType(); Seen.Add("IBody2.GetType returned "+Kind);
        Routes.Add(Key+".type="+Kind.ToString(CultureInfo.InvariantCulture));
        Check(Kind==(int)swBodyType_e.swWireBody,"Feature body is not a wire body");
        return CurveItems(CurveRead(Seen,"IBody2.GetEdges",()=>Body.GetEdges(),Routes,Key+".edges"));
    }
    static object[] CurveItems(object Raw)
    {
        var Values=Raw as System.Array;
        return Values!=null?Values.Cast<object>().ToArray():Raw==null?new object[0]:new[]{Raw};
    }
    static bool CurveFinite(double Value) { return !double.IsNaN(Value) && !double.IsInfinity(Value); }
    static double[] CheckedCurveEvaluation(object Raw,int Derivatives)
    {
        var Values=Raw as double[];
        int Count=3*(Derivatives+1);
        if(Values==null || Values.Length!=Count+1)
            throw new InvalidOperationException("Invalid ICurve.Evaluate2 length: expected "+(Count+1)+", received "+(Values==null?"null":Values.Length.ToString()));
        long Status=BitConverter.DoubleToInt64Bits(Values[Count]) & 0xffffffffL;
        if(Status!=1) throw new InvalidOperationException("ICurve.Evaluate2 failed: packed status "+Status);
        for(int Index=0;Index<Count;Index++)
            if(!CurveFinite(Values[Index])) throw new InvalidOperationException("Nonfinite ICurve.Evaluate2 component "+Index);
        return Values;
    }
    static double[] CurvePoint(object Value)
    {
        var Data=Value as double[];
        Check(Data!=null && Data.Length>=3 && Data.Take(3).All(CurveFinite),"Invalid curve point: "+CurveValueKind(Value));
        return Data.Take(3).Select(Coordinate=>Coordinate*1000).ToArray();
    }
    static object CurveEdgeEndpoint(ICurve Curve,object Raw)
    {
        var Point=Raw as double[];
        if(Point==null || Point.Length!=3 || !Point.All(CurveFinite))
            return Row("status","invalid edge endpoint");
        var Values=Curve.GetClosestPointOn(Point[0],Point[1],Point[2]) as double[];
        if(Values==null || Values.Length!=5 || !Values.Take(4).All(CurveFinite))
            return Row("status","invalid curve closest point","edge_xyz_m",Point);
        return Row("status","observed","edge_xyz_m",Point,"curve_xyz_m",Values.Take(3).ToArray(),"parameter",Values[3]);
    }

    static Dictionary<string,object> MeasureCurveSegment(object Raw,List<string> Seen)
    {
        var Edge=Raw as IEdge;
        var Curve=Raw as ICurve;
        Func<object> EdgeDiagnostic=null;
        double Start,End;
        if(Edge!=null) {
            Curve=CurveRead(Seen,"IEdge.GetCurve",()=>Edge.GetCurve()) as ICurve
                ?? CurveRead(Seen,"IEdge.IGetCurve",()=>Edge.IGetCurve()) as ICurve;
            Check(Curve!=null,"Edge has no usable curve");
            var Param=Edge.GetCurveParams3();
            Check(Param!=null,"IEdge.GetCurveParams3 returned null");
            Start=Param.UMinValue; End=Param.UMaxValue;
            var EdgeStart=Param.StartPoint as double[];
            var EdgeEnd=Param.EndPoint as double[];
            Check(EdgeStart!=null && EdgeStart.Length==3 && EdgeStart.All(CurveFinite)
                && EdgeEnd!=null && EdgeEnd.Length==3 && EdgeEnd.All(CurveFinite),"Invalid edge endpoints");
            Func<double,double,bool> Matches=(Lower,Upper)=> {
                try {
                    var First=CheckedCurveEvaluation(Curve.Evaluate2(Lower,0),0);
                    var Last=CheckedCurveEvaluation(Curve.Evaluate2(Upper,0),0);
                    Func<double[],double[],bool> Same=(A,B)=>Enumerable.Range(0,3).All(Index=>Math.Abs(A[Index]-B[Index])<=1e-8);
                    return (Same(First,EdgeStart) && Same(Last,EdgeEnd)) || (Same(First,EdgeEnd) && Same(Last,EdgeStart));
                } catch(InvalidOperationException) { return false; }
            };
            Check(CurveFinite(Start) && CurveFinite(End) && End>Start,"Invalid edge trim");
            if(!Matches(Start,End)) {
                double Lower=-End, Upper=-Start;
                Check(Matches(Lower,Upper),"Edge parameters do not match curve endpoints");
                Start=Lower; End=Upper;
            }
            EdgeDiagnostic=()=>Row("sense",Param.Sense,"start",CurveEdgeEndpoint(Curve,Param.StartPoint),
                "end",CurveEdgeEndpoint(Curve,Param.EndPoint));
        } else {
            Check(Curve!=null,"Expected an edge or a curve");
            bool Closed,Periodic;
            Check(Curve.GetEndParams(out Start,out End,out Closed,out Periodic),"ICurve.GetEndParams returned false");
        }
        Check(CurveFinite(Start) && CurveFinite(End) && End>Start,"Invalid curve trim ["+Start+", "+End+"]");
        double Length=Curve.GetLength3(Start,End)*1000;
        Check(CurveFinite(Length) && Length>0,"Invalid curve length: "+Length);
        var Samples=Enumerable.Range(0,161).Select(Index=>CurvePoint(CheckedCurveEvaluation(Curve.Evaluate2(
            Index==160?End:Start+(End-Start)*Index/160.0,0),0))).ToArray();
        var Targets=new[]{new[]{0.0,0,0},new[]{.010,.005,.005},new[]{.020,0,.010}};
        var Closest=Targets.Select(Target=>CurvePoint(Edge!=null?Edge.GetClosestPointOn(Target[0],Target[1],Target[2])
            :Curve.GetClosestPointOn(Target[0],Target[1],Target[2]))).ToArray();
        var Result=Row("raw_type",CurveValueKind(Raw),"trim",new[]{Start,End},"endpoints_mm",new[]{Samples[0],Samples[160]},
            "length_mm",Length,"samples_mm",Samples,"closest_mm",Closest);
        if(EdgeDiagnostic!=null) Result["edge_parameter_diagnostic"]=EdgeDiagnostic();
        return Result;
    }
    static Dictionary<string,object>[] CurveRoute(List<string> Seen,List<string> Routes,int? Count,
        string Key,string Route,Func<object[]> Read)
    {
        string ItemsRead="?", Stage="read";
        try {
            var Items=Read();
            ItemsRead=Items.Length.ToString(CultureInfo.InvariantCulture);
            Seen.Add(Route+" returned "+Items.Length+" item(s): "+string.Join(", ",Items.Select(CurveValueKind)));
            Stage="count";
            Check(Items.Length>0 && (!Count.HasValue || Items.Length==Count.Value),"Segment count differs");
            Stage="measure";
            var Segments=Items.Select(Item=>MeasureCurveSegment(Item,Seen)).ToArray();
            Seen.Add(Route+" measured "+Segments.Length+" segment(s)");
            Routes.Add(Key+"="+ItemsRead+"/ok");
            return Segments;
        } catch(Exception Error) {
            if(!CurveReadFailure(Error)) throw;
            Routes.Add(Key+"="+ItemsRead+"/"+Stage+"!"+Error.HResult.ToString("X8"));
            Seen.Add(Route+" rejected ("+Error.GetType().Name+" 0x"+Error.HResult.ToString("X8")+"): "+Error.Message);
            return null;
        }
    }
    static Dictionary<string,object>[] TryReferenceSegments(IFeature Owner,List<string> Seen,List<string> Routes,out int? Count)
    {
        var Specific=CurveRead(Seen,"IFeature.GetSpecificFeature2",()=>Owner.GetSpecificFeature2(),Routes,"specific");
        var Ref=Specific as IReferenceCurve;
        Count=Ref==null?null:CurveRead(Seen,"IReferenceCurve.GetSegmentCount",()=>Ref.GetSegmentCount()) as int?;
        int NativeCount=Count.GetValueOrDefault();
        Dictionary<string,object>[] Segments=null;
        if(Ref!=null) {
            Segments=CurveRoute(Seen,Routes,Count,"typed","IReferenceCurve.IGetFirstSegment/IGetNextSegment",
                    ()=>CurveWalk(NativeCount,()=>Ref.IGetFirstSegment(),()=>Ref.IGetNextSegment()))
                ?? CurveRoute(Seen,Routes,Count,"array","IReferenceCurve.GetSegments",
                    ()=>CurveItems(CurveRead(Seen,"GetSegments payload",()=>Ref.GetSegments(),Routes,"array.raw")))
                ?? CurveRoute(Seen,Routes,Count,"iter","IReferenceCurve.GetFirstSegment/GetNextSegment",
                    ()=>CurveWalk(NativeCount,()=>Ref.GetFirstSegment(),()=>Ref.GetNextSegment()));
        } else {
            Seen.Add("IReferenceCurve segment accessors unavailable");
            Routes.Add("ref=unavailable");
        }
        Segments=Segments
            ?? CurveRoute(Seen,Routes,Count,"body","IFeature.GetBody/IBody2.GetEdges",
                ()=>CurveBodyEdges(CurveRead(Seen,"IFeature.GetBody",()=>Owner.GetBody(),Routes,"body.raw"),Seen,Routes,"body"))
            ?? CurveRoute(Seen,Routes,Count,"ibody","IFeature.IGetBody/IBody2.GetEdges",
                ()=>CurveBodyEdges(CurveRead(Seen,"IFeature.IGetBody",()=>Owner.IGetBody(),Routes,"ibody.raw"),Seen,Routes,"ibody"))
            ?? CurveRoute(Seen,Routes,Count,"direct","IFeature.GetSpecificFeature2 as geometry",
                ()=>Specific is IBody2?CurveBodyEdges(Specific,Seen,Routes,"direct"):CurveItems(Specific));
        if(Segments==null) CurveRead(Seen,"IFeature.GetDefinition (input controls)",()=>Owner.GetDefinition(),Routes,"def");
        return Segments;
    }
    Dictionary<string,object>[] ReadSavedReferenceSegments(IModelDoc2 Document,IFeature Owner,int? Count,
        Dictionary<string,object> Reading,List<string> Seen,List<string> Routes)
    {
        Check(Document.GetType()==(int)swDocumentTypes_e.swDocPART,"Reference curve snapshot requires a part");
        string Name=Owner.Name, Kind=Owner.GetTypeName2(), SourcePath=Document.GetPathName();
        string Configuration=Document.ConfigurationManager.ActiveConfiguration.Name;
        var Active=app.IActiveDoc2;
        int Documents=app.GetDocumentCount();
        var DirectoryName=Path.Combine(output,TextValue(configuredCase,"recipe"),"curve-witnesses");
        Directory.CreateDirectory(DirectoryName);
        string PathName=Path.Combine(DirectoryName,Guid.NewGuid().ToString("N").Substring(0,16)+".SLDPRT");
        Document.ClearSelection2(true);
        var Saved=Save(Document,PathName,true);
        string Pin=TextValue(Saved,"sha256");
        Check(Document.GetPathName()==SourcePath && app.GetDocumentCount()==Documents,"Curve snapshot changed source identity");
        var Witness=Row("basis","saved_current_native_state","save",Saved,"configuration",Configuration,
            "feature_name",Name,"feature_type",Kind,"source_native_segment_count",Count);
        Reading["curve_segment_snapshot"]=Witness;
        object Status;
        IModelDoc2 Snapshot=null;
        Exception Failure=null;
        try {
            Snapshot=Open(PathName,out Status,false,true);
            Witness["open_status"]=Status;
            Check(Snapshot.ConfigurationManager.ActiveConfiguration.Name==Configuration,"Curve snapshot configuration differs");
            var CopyOwner=Features(Snapshot).Single(Feature=>Feature.Name==Name && Feature.GetTypeName2()==Kind);
            bool Warning;
            Check(!CopyOwner.IsSuppressed() && CopyOwner.GetErrorCode2(out Warning)==0 && !Warning,"Curve snapshot owner has errors");
            var CopySeen=new List<string>();
            var CopyRoutes=new List<string>();
            int? CopyCount;
            var Segments=TryReferenceSegments(CopyOwner,CopySeen,CopyRoutes,out CopyCount);
            Seen.AddRange(CopySeen.Select(Item=>"snapshot: "+Item));
            Routes.AddRange(CopyRoutes.Select(Item=>"snapshot."+Item));
            Witness["native_segment_count"]=CopyCount;
            if(Segments==null || !CopyCount.HasValue || CopyCount.Value!=Segments.Length
                || (Count.HasValue && CopyCount!=Count)) {
                Seen.Add("Saved reference curve segment census differs");
                Routes.Add("snapshot.count=mismatch");
                return null;
            }
            Check(Hash(PathName)==Pin,"Curve snapshot bytes changed during measurement");
            return Segments;
        } catch(Exception Error) {
            Failure=Error;
            throw;
        } finally {
            RunDocumentCleanup(()=>{
                try {
                    if(Snapshot!=null) CloseFailedOpen(Snapshot,PathName,Documents);
                } finally {
                    if(Active!=null && !Object.ReferenceEquals(app.IActiveDoc2,Active)) {
                        int Error=0;
                        var Activated=app.ActivateDoc3(Active.GetTitle(),false,(int)swRebuildOnActivation_e.swDontRebuildActiveDoc,ref Error);
                        Check(Activated!=null && Error==0 && Object.ReferenceEquals(Activated,Active),"Restore active document after curve snapshot");
                    }
                }
                Check(Hash(PathName)==Pin && Document.GetPathName()==SourcePath && app.GetDocumentCount()==Documents
                    && Document.ConfigurationManager.ActiveConfiguration.Name==Configuration,
                    "Curve snapshot cleanup changed document identity or saved bytes");
            },Cleanup=>{
                if(Failure==null) throw Cleanup;
                Failure.Data["curve_snapshot_cleanup_failure"]=Cleanup.ToString();
            });
        }
    }
    void ReadReferenceSegments(IModelDoc2 Document,IFeature Owner,Dictionary<string,object> Reading,string Label,string Method)
    {
        var Seen=new List<string>();
        var Routes=new List<string>();
        int? Count;
        var Segments=TryReferenceSegments(Owner,Seen,Routes,out Count);
        try {
            if(Segments==null) Segments=ReadSavedReferenceSegments(Document,Owner,Count,Reading,Seen,Routes);
            Check(Segments!=null,"Reference curve geometry unavailable ["+Label+"/"+Method+
                " native="+(Count.HasValue?Count.Value.ToString(CultureInfo.InvariantCulture):"?")+" "+
                string.Join(" ",Routes)+"] Details: "+string.Join("; ",Seen));
        } catch(Exception failure) {
            failure.Data["curve_geometry_failure"]=Row("label",Label,"method",Method,"native_segment_count",Count,
                "routes",Routes.ToArray(),"details",Seen.ToArray(),"partial_reading",Reading);
            throw;
        }
        Reading["curve_segments"]=Segments;
        Reading["curve_segment_count"]=Segments.Length;
        Reading["curve_native_segment_count"]=Count;
        Reading["curve_segment_routes"]=Seen.ToArray();
    }
    Dictionary<string,object> CurveMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==(Method=="helix" || Method=="composite" || Method=="ref-points"?1:0) && Array(Part.GetBodies2(1,false)).Length==0,"Reference curve body census differs");
        Reading["surface_body_count"]=0; if(Solids.Length==1) Reading["result_body"]=MirrorBodyWitness(Solids[0],MirrorMass(Solids[0]));
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="CurveFeature");
        ReadReferenceSegments(Document,Owner,Reading,Label,Method);
        if(Method=="composite") {
            var Expected=CurveSourceEdges(Document); var Data=Owner.GetDefinition() as ICompositeCurveFeatureData;
            Check(Data!=null && Data.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access composite curve sources");
            try {
                object Types; var Sources=Array(Data.GetEntitiesToJoin(out Types));
                Reading["curve_controls"]=Row("source_count",Data.GetEntitiesToJoinCount(),"source_types",Types,
                    "source_equalities",Sources.Select(Item=>Expected.Select(Target=>app.IsSame(Item,Target)).ToArray()).ToArray());
            } finally { Data.ReleaseSelectionAccess(); }
        } else if(Method=="ref-points") {
            var Expected=CurveSourcePoints(Document); var Data=Owner.GetDefinition() as IReferencePointCurveFeatureData;
            Check(Data!=null && Data.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access reference point curve sources");
            try {
                object Types; var Sources=Array(Data.GetThroughPoints(out Types));
                Reading["curve_controls"]=Row("source_count",Data.GetThroughPointCount(),"source_types",Types,"closed",Data.ClosedCurve,
                    "source_equalities",Sources.Select(Item=>Expected.Select(Target=>app.IsSame(Item,Target)).ToArray()).ToArray());
            } finally { Data.ReleaseSelectionAccess(); }
        } else if(Method=="xyz") {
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
