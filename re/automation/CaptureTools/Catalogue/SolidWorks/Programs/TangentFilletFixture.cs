// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    const string TangentFixtureSchema = "kit-solidworks-tangent-fillet-fixture/1";
    const string TangentFixtureAuthor = "TangentFilletAuthor.json";
    const string TangentFixtureReopen = "TangentFilletReopen.json";
    const string TangentFixtureFeature = "TangentChallengeFillet";
    static readonly string[] TangentFixtureFiles = {"Seed.SLDPRT", "PropagationOff.SLDPRT", "PropagationOn.SLDPRT"};

    sealed class TangentFixturePlan
    {
        public readonly double Width, Height, Depth, Corner, Radius, ExitAngle, ExitDrop;
        public readonly string Schema;
        public bool IsBoundary { get { return Schema == TangentBoundarySchema; } }
        public readonly double[][] Profile;
        public TangentFixturePlan(Dictionary<string,object> Request)
        {
            Schema=TextValue(Request,"schema");
            Check(Request.Count == (IsBoundary ? 8 : 7) && (Schema == TangentFixtureSchema || IsBoundary)
                && TextValue(Request,"role") == "native-switch-challenge", "Unexpected tangent fixture request");
            Width = Millimetres(Request,"width_mm");
            Height = Millimetres(Request,"height_mm");
            Depth = Millimetres(Request,"depth_mm");
            Corner = Millimetres(Request,"corner_radius_mm");
            Radius = Millimetres(Request,"fillet_radius_mm");
            Check(Width>=.025 && Width<=.100 && Height>=.020 && Height<=.100 && Depth>=.008 && Depth<=.050
                && Corner>=.004 && Corner<=Math.Min(Width,Height)/3
                && Radius>=.0005 && Radius<=Math.Min(Corner/3,Depth/4),"Tangent fixture dimensions are outside the bounded domain");
            ExitAngle=TangentBoundaryAngle(Request,Schema);
            ExitDrop=(Width-Corner)*Math.Tan(ExitAngle*Math.PI/180);
            Check(Height-ExitDrop>=Math.Max(Corner,3*Radius),"Tangent boundary continuation has insufficient clearance");
            Profile = new[]{Vector(0,0,0), Vector(Width,0,0), Vector(Width,Height-Corner,0),
                            Vector(Width-Corner,Height,0), Vector(0,Height-ExitDrop,0)};
        }
        public double[] ArcCenter(double Z) { return Vector(Width-Corner,Height-Corner,Z); }
        public double[] ArcMidpoint()
        {
            double Shift = Corner / Math.Sqrt(2);
            return Vector(Width-Corner+Shift,Height-Corner+Shift,0);
        }
        public double[] Top(int Index) { return Vector(Profile[Index][0],Profile[Index][1],Depth); }
        public double SeedVolume() { return (Width*Height - Corner*Corner*(1-Math.PI/4) - (Width-Corner)*ExitDrop/2)*Depth*1e9; }
    }

    public static string PrepareTangentFilletFixture(string RequestPath)
    {
        string Pin;
        var Plan = ReadTangentFixture(RequestPath,out Pin);
        var Prepared=Row("schema",Plan.Schema,"request_sha256",Pin,
            "profile_m",Plan.Profile,"arc_center_m",Plan.ArcCenter(0),"arc_midpoint_m",Plan.ArcMidpoint(),
            "authored_edge_m",new[]{Plan.Top(1),Plan.Top(2)},"arc_top_m",new[]{Plan.Top(2),Plan.Top(3)},
            "tangent_continuation_m",new[]{Plan.Top(3),Plan.Top(4)},"seed_volume_mm3",Plan.SeedVolume(),
            "saves",TangentFixtureFiles,"initial_flags",new[]{false,true});
        if(Plan.IsBoundary) Prepared["boundary"]=Row("mode","sharp_exit","entry_angle_deg",0,"exit_angle_deg",Plan.ExitAngle);
        return Json.Serialize(Prepared);
    }

    static TangentFixturePlan ReadTangentFixture(string RequestPath,out string Pin)
    {
        Check(Path.IsPathRooted(RequestPath) && File.Exists(RequestPath),"Tangent fixture requires an absolute request file");
        var Canonical=SketchOutputPaths.Child(Path.GetDirectoryName(RequestPath),Path.GetFileName(RequestPath));
        Pin=Hash(Canonical);
        var Plan=new TangentFixturePlan(Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Canonical)));
        Check(Hash(Canonical)==Pin,"Tangent fixture request changed while reading");
        return Plan;
    }

    static bool TangentSameEdge(double[][] Edge,double[] First,double[] Last)
    {
        return Edge!=null && Edge.Length==2 && ((FilletPoint(Edge[0],First) && FilletPoint(Edge[1],Last))
             || (FilletPoint(Edge[1],First) && FilletPoint(Edge[0],Last)));
    }

    // Public to exercise the exact compiled native selector at an offline process boundary.
    public static int TangentFilletEdgeIndex(double[][][] Edges,double[][] Endpoints)
    {
        Check(Endpoints!=null && Endpoints.Length==2,"Missing tangent fixture endpoints");
        var Match = Enumerable.Range(0,Edges.Length).Where(i=>TangentSameEdge(Edges[i],Endpoints[0],Endpoints[1])).ToArray();
        Check(Match.Length==1,"Tangent fixture requires exactly one matching authored edge");
        return Match[0];
    }

    IFeature BuildTangentFixtureProfile(IModelDoc2 Document,TangentFixturePlan Plan)
    {
        var Sketch = BeginSketch(Document,"XY",null);
        var Manager = Document.SketchManager;
        var Local = Plan.Profile.Select(Point=>Transform(Point,Sketch.ModelToSketchTransform)).ToArray();
        var Mid = Transform(Plan.ArcMidpoint(),Sketch.ModelToSketchTransform);
        var Segments = new List<ISketchSegment>();
        bool Prior = Manager.AddToDB;
        try {
            Manager.AddToDB = true;
            for(int Index=0;Index<Local.Length;Index++) {
                var Start=Local[Index]; var End=Local[(Index+1)%Local.Length];
                var Segment = Index==2 ? Manager.Create3PointArc(Start[0],Start[1],0,End[0],End[1],0,Mid[0],Mid[1],0)
                    : Manager.CreateLine(Start[0],Start[1],0,End[0],End[1],0);
                Check(Segment!=null,"Create authored tangent fixture contour");
                Segments.Add((ISketchSegment)Segment);
            }
        } finally { Manager.AddToDB = Prior; }
        var Arc = (ISketchArc)Segments[2];
        Check(Math.Abs(Arc.GetRadius()-Plan.Corner)<=1e-9,"Authored tangent seed arc radius changed");
        foreach(var Segment in Segments) {
            Document.ClearSelection2(true);
            Select(Segment);
            Document.SketchAddConstraints("sgFIXED");
        }
        Rebuild(Document);
        var Profile=EndSketch(Document,Sketch,"TangentSeedProfile");
        Rebuild(Document);
        Check(Sketch.GetSketchRegionCount()==1,"Expected one closed tangent fixture region");
        return Profile;
    }

    static IBody2 TangentBody(IModelDoc2 Document)
    {
        var Part = (IPartDoc)Document;
        Check(Array(Part.GetBodies2(1,false)).Length==0,"Tangent fixture contains surface bodies");
        return Array(Part.GetBodies2(0,false)).Cast<IBody2>().Single();
    }

    static double[][] TangentActualEndpoints(IEdge Edge)
    {
        var Start=Edge.GetStartVertex() as IVertex; var End=Edge.GetEndVertex() as IVertex;
        return Start==null || End==null ? null : new[]{(double[])Start.GetPoint(),(double[])End.GetPoint()};
    }

    static IEdge TangentSeedEdge(IBody2 Body,TangentFixturePlan Plan)
    {
        var Edges=Array(Body.GetEdges()).Cast<IEdge>().ToArray();
        var Straight=Edges.Select(FilletEndpoints).ToArray();
        int Selected=TangentFilletEdgeIndex(Straight,new[]{Plan.Top(1),Plan.Top(2)});
        TangentFilletEdgeIndex(Straight,new[]{Plan.Top(3),Plan.Top(4)});
        var Arc=Edges.Single(E=>TangentSameEdge(TangentActualEndpoints(E),Plan.Top(2),Plan.Top(3)));
        var Curve=(ICurve)Arc.GetCurve();
        var Circle=Curve.IsCircle() ? Curve.CircleParams as double[] : null;
        Check(Circle!=null && Circle.Length>=7 && FilletPoint(Circle.Take(3).ToArray(),Plan.ArcCenter(Plan.Depth))
            && Math.Abs(Math.Abs(Circle[5])-1)<1e-10 && Math.Abs(Circle[6]-Plan.Corner)<1e-9,
            "Measured circular edge does not join the selected edge and its continuation tangentially");
        return Edges[Selected];
    }

    IModelDoc2 BuildTangentFixture(TangentFixturePlan Plan,bool? Propagate)
    {
        var Document=(IModelDoc2)app.INewDocument2(template,0,0,0);
        Check(Document!=null,"Create tangent fillet fixture part");
        try {
            Units(Document,5);
            var Profile=BuildTangentFixtureProfile(Document,Plan);
            Extrusion(Document,Profile,"TangentSeed",IsFrameFlip((ISketch)Profile.GetSpecificFeature2(),"XY"),Plan.Depth,false,false);
            Rebuild(Document);
            var Body=TangentBody(Document);
            var Seed=Measure(Document,"tangent seed",false);
            Check(Math.Abs(NumberValue(Seed,"volume_mm3")-Plan.SeedVolume())<1e-4,"Native seed volume differs from generated profile");
            var Edge=TangentSeedEdge(Body,Plan);
            if(Propagate.HasValue) {
                Document.ClearSelection2(true);
                var Selection=((ISelectionMgr)Document.SelectionManager).CreateSelectData();
                Selection.Mark=1;
                Check(((IEntity)Edge).Select4(false,Selection),"Select the proved top tangent seed edge");
                var Definition=Document.FeatureManager.CreateDefinition(FilletDefinitionId) as ISimpleFilletFeatureData2;
                Check(Definition!=null && Definition.Initialize(ConstantRadiusFilletType),"Initialize tangent fixture fillet");
                Definition.ConicTypeForCrossSectionProfile=CircularFilletProfile;
                Definition.AsymmetricFillet=false;
                Definition.CurvatureContinuous=false;
                Definition.IsMultipleRadius=false;
                Definition.ConstantWidth=false;
                Definition.RoundCorners=false;
                Definition.OverflowType=DefaultFilletOverflow;
                Definition.PropagateToTangentFaces=Propagate.Value;
                Definition.DefaultRadius=Plan.Radius;
                var Feature=Document.FeatureManager.CreateFeature(Definition) as IFeature;
                Check(Feature!=null,"Create the tangent fixture fillet");
                Feature.Name=TangentFixtureFeature;
                Document.ClearSelection2(true);
                Rebuild(Document);
            }
            return Document;
        } catch(Exception Failure) { CloseAfterFailure(Document,Failure); throw; }
    }

    static string TangentSurface(IFace2 Face,TangentFixturePlan Plan)
    {
        var Surface=(ISurface)Face.GetSurface();
        if(Surface.IsTorus()) return Plan.IsBoundary && TangentBoundaryCorner(Face.GetBox() as double[],Plan) ? "corner-torus" : "torus";
        if(!Surface.IsCylinder()) return Surface.IsPlane()?"plane":"other";
        var Cylinder=Surface.CylinderParams as double[];
        Check(Cylinder!=null && Cylinder.Length>=7,"Incomplete native fillet cylinder");
        if(Math.Abs(Cylinder[6]-Plan.Radius)>1e-8 || Math.Abs(Cylinder[2]-(Plan.Depth-Plan.Radius))>1e-8)
            return "other-cylinder";
        if(Math.Abs(Math.Abs(Cylinder[4])-1)<1e-9 && Math.Abs(Cylinder[0]-(Plan.Width-Plan.Radius))<1e-8)
            return "authored-blend";
        if(Plan.IsBoundary) return TangentBoundaryContinuation(Cylinder,Plan) ? "continuation-blend" : "other-cylinder";
        if(Math.Abs(Math.Abs(Cylinder[3])-1)<1e-9 && Math.Abs(Cylinder[1]-(Plan.Height-Plan.Radius))<1e-8)
            return "continuation-blend";
        return "other-cylinder";
    }

    Dictionary<string,object> MeasureTangentFixture(IModelDoc2 Document,TangentFixturePlan Plan,bool? Expected)
    {
        var Body=TangentBody(Document);
        var Read=Measure(Document,"tangent fixture",true);
        var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray();
        var Surfaces=Faces.Select(Face=>TangentSurface(Face,Plan)).ToArray();
        var Fillets=Features(Document).Where(Feature=>Feature.GetTypeName2()=="Fillet").ToArray();
        Read["surface_witnesses"]=Faces.Select((Face,Index)=>{
            var Witness=Row("kind",Surfaces[Index],"area_mm2",Face.GetArea()*1e6,"bounds_m",Face.GetBox());
            if(Plan.IsBoundary) {
                var Surface=(ISurface)Face.GetSurface();
                if(Surface.IsCylinder()) Witness["cylinder_m"]=((double[])Surface.CylinderParams).Take(7).ToArray();
            }
            return Witness;
        }).ToArray();
        Read["authored_blends"]=Surfaces.Count(Kind=>Kind=="authored-blend");
        Read["continuation_blends"]=Surfaces.Count(Kind=>Kind=="continuation-blend");
        Read["torus_count"]=Surfaces.Count(Kind=>Kind=="torus" || Kind=="corner-torus");
        if(Plan.IsBoundary) {
            Read["corner_tori"]=Surfaces.Count(Kind=>Kind=="corner-torus");
            Read["boundary"]=Row("mode","sharp_exit","entry_angle_deg",0,"exit_angle_deg",Plan.ExitAngle);
        }
        if(!Expected.HasValue) {
            Check(Fillets.Length==0 && Math.Abs(NumberValue(Read,"volume_mm3")-Plan.SeedVolume())<1e-4,
                "Fresh seed topology or volume changed");
            TangentSeedEdge(Body,Plan);
            if(Plan.IsBoundary) MapValue(Read["boundary"])["exit_angle_deg"]=TangentBoundaryMeasuredExit(Body,Plan);
            return Read;
        }
        Check(Fillets.Length==1 && Fillets[0].Name==TangentFixtureFeature && !Fillets[0].IsSuppressed(),
            "Fresh fixture fillet owner changed");
        bool Warning=false;
        Check(Fillets[0].GetErrorCode2(out Warning)==0 && !Warning,"Fresh fixture fillet has an operation warning");
        var Definition=Fillets[0].GetDefinition() as ISimpleFilletFeatureData2;
        Check(Definition!=null && Definition.Type==ConstantRadiusFilletType && Definition.PropagateToTangentFaces==Expected.Value
            && Math.Abs(Definition.DefaultRadius-Plan.Radius)<1e-9,"Fresh fillet switch or radius changed");
        Check(Definition.AccessSelections(Document,null),"Read native fillet seed selection");
        try {
            var Edges=Array(Definition.Edges).Cast<IEdge>().ToArray();
            TangentFilletEdgeIndex(Edges.Select(FilletEndpoints).ToArray(),new[]{Plan.Top(1),Plan.Top(2)});
            Read["tangent_propagation"]=Definition.PropagateToTangentFaces;
            Read["radius_m"]=Definition.DefaultRadius;
            Read["reopened_edges_m"]=Edges.Select(TangentActualEndpoints).ToArray();
        } finally { Definition.ReleaseSelectionAccess(); }
        return Read;
    }

    static string TangentDifferenceHold(Dictionary<string,object>[] Observations)
    {
        var Seed=Observations[0]; var Off=Observations[1]; var On=Observations[2];
        if(NumberValue(Seed,"volume_mm3")<=NumberValue(Off,"volume_mm3")+1e-5
            || NumberValue(Off,"volume_mm3")<=NumberValue(On,"volume_mm3")+1e-5)
            return "Rebuilt tangent fixture shows no incremental removal";
        if((int)Off["authored_blends"]==0 || (int)On["authored_blends"]==0
            || (int)Off["continuation_blends"]!=0 || (int)On["continuation_blends"]==0
            || (int)On["torus_count"]<=(int)Off["torus_count"])
            return "Reopened geometry does not distinguish the tangent chain";
        return null;
    }

    static void CheckTangentControls(Dictionary<string,object> Before,Dictionary<string,object> After)
    {
        var First=Array(Before["center_of_mass_mm"]).Select(Value=>Convert.ToDouble(Value)).ToArray();
        var Last=Array(After["center_of_mass_mm"]).Select(Value=>Convert.ToDouble(Value)).ToArray();
        var Volume=NumberValue(Before,"volume_mm3");
        Check(TextValue(Before,"native_sha256")==TextValue(After,"native_sha256")
            && NumberValue(Before,"body_count")==1 && NumberValue(After,"body_count")==1
            && Volume>0 && Math.Abs(Volume-NumberValue(After,"volume_mm3"))<=Math.Max(1e-7,Volume*1e-10)
            && First.Length==3 && Last.Length==3 && First.Zip(Last,(A,B)=>Math.Abs(A-B)).All(X=>X<=1e-7),
            "Tangent fixture stock controls differ");
    }

    static string TangentPath(string Repository,string Output,string Name)
    {
        var PathName=SketchOutputPaths.Child(Output,Name);
        var Prefix=Path.GetFullPath(Repository).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar;
        Check(!PathName.StartsWith(Prefix,StringComparison.OrdinalIgnoreCase),"Tangent fixture output must be outside the checkout");
        return PathName;
    }

    static void TangentReceipt(string PathName,object Record)
    {
        using(var Writer=new StreamWriter(new FileStream(PathName,FileMode.CreateNew,FileAccess.Write,FileShare.None),Utf8))
            Writer.WriteLine(Json.Serialize(Record));
    }

    internal static void AuthorTangentFilletFixture(ISldWorks Owned,string Repository,string Output,string RequestPath,string RequestSha256)
    {
        string Pin;
        var Plan=ReadTangentFixture(RequestPath,out Pin);
        Check(Pin==RequestSha256,"Owned tangent fixture request differs");
        string Target=TangentPath(Repository,Output,TangentFixtureAuthor);
        var Paths=TangentFixtureFiles.Select(Name=>TangentPath(Repository,Output,Name)).ToArray();
        Check(!File.Exists(Target) && Paths.All(PathName=>!File.Exists(PathName)),"Tangent fixture requires unused author outputs");
        Check(Owned.GetDocumentCount()==0,"Tangent fixture requires an empty author process");
        var Run=new SolidWorksCapture(Owned,Repository,Output);
        var Before=Run.Control("before tangent authoring");
        var Saves=new List<object>();
        bool?[] Switches={null,false,true};
        for(int Index=0;Index<Paths.Length;Index++) {
            var Document=Run.BuildTangentFixture(Plan,Switches[Index]);
            try { Saves.Add(Run.Save(Document,Paths[Index],false)); }
            finally { Run.Close(Document); }
        }
        var After=Run.Control("after tangent authoring");
        CheckTangentControls(Before,After);
        Check(Owned.GetDocumentCount()==0 && Hash(RequestPath)==Pin,"Tangent author scope changed");
        TangentReceipt(Target,Row("schema",TangentFixtureSchema,"request_sha256",Pin,"authoring_pid",Owned.GetProcessID(),
            "build",Owned.RevisionNumber(),"healthy_control_before",Before,"healthy_control_after",After,"saves",Saves));
    }

    internal static void ReopenTangentFilletFixture(ISldWorks Owned,string Repository,string Output,
        string RequestPath,string RequestSha256,string AuthorSha256)
    {
        string Pin;
        var Plan=ReadTangentFixture(RequestPath,out Pin);
        Check(Pin==RequestSha256,"Owned tangent fixture request differs");
        string Author=TangentPath(Repository,Output,TangentFixtureAuthor);
        string Target=TangentPath(Repository,Output,TangentFixtureReopen);
        Check(!File.Exists(Target) && Hash(Author)==AuthorSha256,"Fresh tangent author receipt changed");
        var Authored=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Author));
        Check(TextValue(Authored,"schema")==TangentFixtureSchema && TextValue(Authored,"request_sha256")==Pin,
            "Fresh tangent fixture request differs");
        var Saves=Array(Authored["saves"]).Select(MapValue).ToArray();
        Check(Saves.Length==TangentFixtureFiles.Length,"Tangent fixture archive roster differs");
        var Paths=TangentFixtureFiles.Select(Name=>TangentPath(Repository,Output,Name)).ToArray();
        for(int Index=0;Index<Paths.Length;Index++)
            Check(TextValue(Saves[Index],"file")==TangentFixtureFiles[Index]
                && Hash(Paths[Index])==TextValue(Saves[Index],"sha256"),"Saved tangent fixture archive changed");
        Check(Owned.GetDocumentCount()==0 && Owned.GetProcessID()!=Convert.ToInt32(Authored["authoring_pid"])
            && Owned.RevisionNumber()==TextValue(Authored,"build"),"Tangent fixture requires a separate same-build reopen process");
        var Run=new SolidWorksCapture(Owned,Repository,Output);
        var Before=Run.Control("before tangent reopen");
        var Observations=new Dictionary<string,object>[Paths.Length];
        bool?[] Switches={null,false,true};
        for(int Index=0;Index<Paths.Length;Index++) {
            object OpenStatus;
            var Document=Run.Open(Paths[Index],out OpenStatus,true);
            try {
                Check(Document.IsOpenedReadOnly(),"Tangent fixture requires read-only reopen");
                Rebuild(Document);
                var Observation=Run.MeasureTangentFixture(Document,Plan,Switches[Index]);
                Observation["file"]=TangentFixtureFiles[Index];
                Observation["source_sha256"]=TextValue(Saves[Index],"sha256");
                Observation["open_status"]=OpenStatus;
                Observations[Index]=Observation;
            } finally { Run.Close(Document); }
            Check(Hash(Paths[Index])==TextValue(Saves[Index],"sha256"),"Tangent fixture archive changed during reopen");
        }
        var After=Run.Control("after tangent reopen");
        CheckTangentControls(Before,After);
        CheckTangentControls(MapValue(Authored["healthy_control_before"]),Before);
        Check(Owned.GetDocumentCount()==0 && Hash(Author)==AuthorSha256 && Hash(RequestPath)==Pin,"Tangent reopen scope changed");
        string Hold=Plan.IsBoundary ? TangentBoundaryHold(Observations) : TangentDifferenceHold(Observations);
        TangentReceipt(Target,Row("schema",TangentFixtureSchema,"request_sha256",Pin,"author_sha256",AuthorSha256,
            "authoring_pid",Authored["authoring_pid"],"reopen_pid",Owned.GetProcessID(),"build",Owned.RevisionNumber(),
            "healthy_control_before",Before,"healthy_control_after",After,"observations",Observations,
            "status",Hold==null?"measured_discriminator":"held","reason",Hold,"native_acceptance","not_established"));
    }
}
