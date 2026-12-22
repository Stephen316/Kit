// SPDX-License-Identifier: MIT

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed partial class SolidWorksCapture
{
    static bool IsFeatureInsertProgram(Dictionary<string,object> Program)
    {
        object Operation;
        return Program.TryGetValue("operation",out Operation) && TextValue(MapValue(Operation),"kind")=="feature_insert";
    }

    static readonly Dictionary<string,Type> InsertOwners=new Dictionary<string,Type> {
        {"InsertDome",typeof(IModelDoc2)}, {"InsertRadiateSurface",typeof(IModelDoc2)},
        {"InsertWrapFeature2",typeof(IFeatureManager)}, {"InsertSheetMetalHem2",typeof(IFeatureManager)},
        {"InsertCosmeticThread3",typeof(IFeatureManager)},
        {"InsertSheetMetalLoftedBend2",typeof(IFeatureManager)}, {"InsertRip",typeof(IModelDoc2)},
        {"InsertRuledSurfaceFromEdge2",typeof(IFeatureManager)}, {"InsertFlattenSurface2",typeof(IFeatureManager)},
        {"InsertSewRefSurface",typeof(IFeatureManager)}, {"FeatureCutThicken",typeof(IFeatureManager)},
        {"InsertCutSurface",typeof(IModelDoc2)}, {"InsertProjectedSketch2",typeof(IModelDoc2)},
        {"InsertSplitLineProject",typeof(IModelDoc2)}, {"FeatureFillPattern",typeof(IFeatureManager)}
    };

    static MethodInfo InsertMethod(Dictionary<string,object> Op)
    {
        string Name=TextValue(Op,"member");
        Type Owner;
        Check(InsertOwners.TryGetValue(Name,out Owner) && Owner.Name==TextValue(Op,"owner"),"Unreviewed feature insert member");
        var Arguments=MapValue(Op["arguments"]);
        return Owner.GetMethods().Single(Method=>Method.Name==Name && Method.GetParameters().Length==Arguments.Count
            && Method.GetParameters().All(Parameter=>Arguments.ContainsKey(Parameter.Name) && !Parameter.ParameterType.IsByRef));
    }

    static Type InsertDefinition(Dictionary<string,object> Op)
    {
        string Name=TextValue(Op,"definition");
        var Type=typeof(IFeature).Assembly.GetType(typeof(IFeature).Namespace+"."+Name,true);
        Check(Type.IsInterface && System.Text.RegularExpressions.Regex.IsMatch(Name,@"^I[A-Za-z]+FeatureData[0-9]*$"),
            "Insert readback must use a feature data interface");
        return Type;
    }

    static bool InsertScalar(Type Type)
    {
        return Type==typeof(bool) || Type==typeof(double) || Type==typeof(int) || Type==typeof(string);
    }

    static object InsertArgument(object Value,Type Type)
    {
        if(Value==null && Type.IsInterface) return null;
        Check(InsertScalar(Type) && Value!=null,"Invalid feature insert argument type");
        if(Type==typeof(double)) {
            Check(Value is int || Value is double || Value is decimal,"Feature insert number must be numeric");
            double Number=Convert.ToDouble(Value,CultureInfo.InvariantCulture);
            Check(!double.IsInfinity(Number) && !double.IsNaN(Number),"Feature insert number must be finite");
            return Number;
        }
        Check(Type.IsInstanceOfType(Value),"Invalid feature insert argument value");
        return Value;
    }

    static void CheckFeatureInsertProgram(Dictionary<string,object> Program)
    {
        var Op=MapValue(Program["operation"]); var Arguments=MapValue(Op["arguments"]);
        var Readback=MapValue(Op["readback"]); var Definition=InsertDefinition(Op);
        Check(Readback.Count>0,"Feature insert requires definition readback");
        foreach(var Parameter in InsertMethod(Op).GetParameters())
            InsertArgument(Arguments[Parameter.Name],Parameter.ParameterType);
        if(TextValue(Op,"member")=="FeatureFillPattern") {
            Check(Enum.IsDefined(typeof(swPatternLayoutType_e),Arguments["PatternLayoutType"])
                && Enum.IsDefined(typeof(swPatternLayoutSpacingType_e),Arguments["LayoutSpacingType"])
                && Enum.IsDefined(typeof(swFeaturesToPatternType_e),Arguments["FeaturesToPatternType"])
                && Enum.IsDefined(typeof(swCreateSeedCutType_e),Arguments["CreateSeedCutType"]),
                "Invalid fill pattern enum value");
        }
        foreach(var Read in Readback) {
            var Property=Definition.GetProperty(Read.Key);
            Check(Property!=null && Property.CanRead,"Unknown feature insert readback");
            InsertArgument(Read.Value is string?Arguments[(string)Read.Value]:Read.Value,Property.PropertyType);
        }
        var Controls=MapValue(Op["controls"]); var Bindings=MapValue(Program["bindings"]);
        Check(Controls.Count==Bindings.Count,"Feature insert bindings must match controls");
        foreach(var Control in Controls) {
            string Name=(string)Control.Value;
            var Binding=MapValue(Bindings[Control.Key]);
            Check(Readback.ContainsKey(Name) && Definition.GetProperty(Name).PropertyType==typeof(double)
                && Definition.GetProperty(Name).CanWrite && TextValue(Binding,"owner")=="RecipeFeature"
                && TextValue(Binding,"field")=="definition."+Name,"Invalid feature insert driving property");
        }
    }

    static void CheckFeatureInsertCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]);
        Check(Options.Count==4 && TextValue(Options,"basis")=="XY" && NumberValue(Options,"direction")==1
            && TextValue(Options,"variant")=="baseline" && NumberValue(Program,"schema")==1
            && Array(Program["variants"]).Length==0,"Invalid feature insert envelope");
        CheckFeatureInsertProgram(Program);
        var Parameters=MapValue(Case["parameters"]); var Controls=MapValue(MapValue(Program["operation"])["controls"]);
        var Edits=Array(Program["edits"]).Select(MapValue).ToArray();
        Check(Parameters.Count==Controls.Count && Edits.Length==Controls.Count
            && Edits.Select(Edit=>TextValue(Edit,"parameter")).OrderBy(Name=>Name).SequenceEqual(Controls.Keys.OrderBy(Name=>Name)),
            "Feature insert edit roster differs from controls");
        foreach(var Edit in Edits) CheckFeatureInsertProgram(MapValue(Edit["program"]));
    }

    static double[] InsertVector(Dictionary<string,object> Spec,string Key)
    {
        return Array(Spec[Key]).Select(Value=>Convert.ToDouble(Value,CultureInfo.InvariantCulture)).ToArray();
    }

    static object InsertSelection(IModelDoc2 Document,Dictionary<string,object> Spec)
    {
        string Kind=TextValue(Spec,"kind");
        if(Kind=="feature") return Features(Document).Single(Feature=>Feature.Name==TextValue(Spec,"name"));
        if(Kind=="face") return ReferenceFace(Document,InsertVector(Spec,"normal"));
        if(Kind=="face_edge") return Array(ReferenceFace(Document,InsertVector(Spec,"normal")).GetEdges()).Cast<IEdge>().Single();
        if(Kind=="edge") return ReferenceEdge(Document,InsertVector(Spec,"start_m"),InsertVector(Spec,"end_m"));
        string BodyType=Spec.ContainsKey("body_type")?TextValue(Spec,"body_type"):"solid";
        Check(BodyType=="solid" || BodyType=="surface","Unknown feature insert body type");
        var Bodies=Array(((IPartDoc)Document).GetBodies2(BodyType=="solid"?0:1,false)).Cast<IBody2>();
        if(Spec.ContainsKey("feature")) {
            var Feature=Features(Document).Single(Item=>Item.Name==TextValue(Spec,"feature"));
            return Array(Feature.GetFaces()).Cast<IFace2>().Select(Face=>(IBody2)Face.GetBody()).Distinct().Single();
        }
        var Body=Bodies.Single();
        switch(Kind) {
            case "vertex":
                var Point=InsertVector(Spec,"point_m");
                return Array(Body.GetVertices()).Cast<IVertex>().Single(Vertex=>ReferenceNear((double[])Vertex.GetPoint(),Point));
            case "single_face": return Array(Body.GetFaces()).Cast<IFace2>().Single();
            case "body": return Body;
            default: throw new ArgumentException("Unknown feature insert selection");
        }
    }

    void InsertSetup(IModelDoc2 Document,Dictionary<string,object> Step)
    {
        string Kind=TextValue(Step,"kind"), Name=TextValue(Step,"name");
        Document.ClearSelection2(true);
        if(Kind=="plane") {
            double Offset=NumberValue(Step,"offset_mm");
            Check(Offset!=0 && Features(Document).Single(Feature=>Feature.Name==TextValue(Step,"from")).Select2(false,0),
                "Select feature insert offset plane reference");
            int Constraint=(int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_Distance;
            if(Offset<0) Constraint|=(int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_OptionFlip;
            var Plane=Document.FeatureManager.InsertRefPlane(Constraint,Math.Abs(Offset)*.001,0,0,0,0) as IFeature;
            Check(Plane!=null && Plane.GetTypeName2()=="RefPlane","Create feature insert offset plane");
            Plane.Name=Name;
        } else if(Kind=="rectangle_sketch") {
            var Plane=Features(Document).Single(Feature=>Feature.Name==TextValue(Step,"plane"));
            var Start=InsertVector(Step,"start_mm"); var End=InsertVector(Step,"end_mm");
            Check(Start.Length==3 && End.Length==3 && Start[2]==End[2],"Insert sketch must lie on its XY plane");
            LoftSketch(Document,Plane,null,Name,Start[2],Start[0],Start[1],End[0],End[1],false);
        } else if(Kind=="polyline_sketch") {
            var Plane=Features(Document).Single(Feature=>Feature.Name==TextValue(Step,"plane"));
            Check(Plane.Select2(false,0),"Select insert polyline plane");
            Document.SketchManager.InsertSketch(true);
            var Sketch=Document.SketchManager.ActiveSketch as ISketch;
            Check(Sketch!=null,"Enter insert polyline sketch");
            var Points=Array(Step["points_mm"]).Select(Point=>Transform(Array(Point).Select(Value=>Convert.ToDouble(Value)*.001).ToArray(),
                Sketch.ModelToSketchTransform)).ToArray();
            Check(Points.Length>=2 && Points.All(Point=>Math.Abs(Point[2])<1e-8),"Insert polyline must lie on its plane");
            var Segments=Points.Zip(Points.Skip(1),(A,B)=>ExactLine(Document,A[0],A[1],B[0],B[1])).ToArray();
            foreach(var Segment in Segments) FixSegment(Document,Segment);
            EndSketch(Document,Sketch,Name);
        } else if(Kind=="planar_surface" || Kind=="loft_surface") {
            var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
            var Profiles=Array(Step["profiles"]).Cast<string>().ToArray();
            for(int Index=0;Index<Profiles.Length;Index++)
                Check(Features(Document).Single(Feature=>Feature.Name==Profiles[Index]).Select2(Index>0,1),"Select insert surface profile");
            if(Kind=="planar_surface") Check(Document.InsertPlanarRefSurface(),"Create planar insert surface");
            else Document.InsertLoftRefSurface2(false,false,false,1,0,0);
            Rebuild(Document);
            ReferenceCreated(Document,Before,Kind=="planar_surface"?"PlanarSurface":"BlendRefSurface").Name=Name;
        } else if(Kind=="shell") {
            var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
            ReferenceSelect(Document,ReferenceFace(Document,InsertVector(Step,"normal")),false,1);
            Document.InsertFeatureShell(Millimetres(Step,"thickness_mm"),false);
            Rebuild(Document);
            ReferenceCreated(Document,Before,"Shell").Name=Name;
        } else throw new ArgumentException("Unknown feature insert setup step");
        Document.ClearSelection2(true);
        Rebuild(Document);
    }

    static object[] FillPatternSelections(ISelectionMgr Selection,int Mark)
    {
        return Enumerable.Range(1,Selection.GetSelectedObjectCount2(Mark))
            .Select(Index=>Selection.GetSelectedObject6(Index,Mark)).ToArray();
    }

    static int FillPatternMark(int Mark,bool NativeMarks)
    {
        return NativeMarks?Mark:Mark==1?16384:Mark==2?1:Mark;
    }

    static DispatchWrapper[] FillPatternDispatchArray(object[] Entities)
    {
        Check(Entities.All(Entity=>Entity!=null),"Fill pattern reference is null");
        return Entities.Select(Entity=>new DispatchWrapper(Entity)).ToArray();
    }

    static IEdge FillPatternBoundaryDirection(object[] Boundary)
    {
        return Boundary.OfType<IFace2>()
            .SelectMany(Face=>Array(Face.GetEdges()).Cast<IEdge>())
            .Select(Edge=>new {Edge,Points=FilletEndpoints(Edge)})
            .Where(Item=>Item.Points!=null)
            .OrderByDescending(Item=>Item.Points[0].Zip(Item.Points[1],(A,B)=>(A-B)*(A-B)).Sum())
            .ThenBy(Item=>Math.Min(Item.Points[0][0],Item.Points[1][0]))
            .ThenBy(Item=>Math.Min(Item.Points[0][1],Item.Points[1][1]))
            .ThenBy(Item=>Math.Min(Item.Points[0][2],Item.Points[1][2]))
            .ThenBy(Item=>Math.Max(Item.Points[0][0],Item.Points[1][0]))
            .ThenBy(Item=>Math.Max(Item.Points[0][1],Item.Points[1][1]))
            .ThenBy(Item=>Math.Max(Item.Points[0][2],Item.Points[1][2]))
            .Select(Item=>Item.Edge).FirstOrDefault();
    }

    void SelectFillPatternReference(IModelDoc2 Document,object Entity,bool Append,int Mark)
    {
        ReferenceSelect(Document,Entity,Append,Mark);
        var Face=Entity as IFace2;
        if(Face==null) return;
        var Box=(double[])Face.GetBox();
        var Point=(double[])Face.GetClosestPointOn((Box[0]+Box[3])/2,(Box[1]+Box[4])/2,(Box[2]+Box[5])/2);
        var Selection=(ISelectionMgr)Document.SelectionManager;
        int Index=Selection.GetSelectedObjectCount2(Mark);
        Check(Point!=null && Point.Length>=3 && Selection.SetSelectionPoint2(Index,Mark,Point[0],Point[1],Point[2]),
            "Set fill pattern face selection point");
        programCalls.Add(Row("method","ISelectionMgr.SetSelectionPoint2","arguments",new object[]{Index,Mark,Point[0],Point[1],Point[2]}));
    }

    IFeature CreateFillPattern(IModelDoc2 Document,Dictionary<string,object> Op)
    {
        var Manager=Document.FeatureManager;
        var Arguments=MapValue(Op["arguments"]);
        var Layout=(swPatternLayoutType_e)(int)Arguments["PatternLayoutType"];
        var Spacing=(swPatternLayoutSpacingType_e)(int)Arguments["LayoutSpacingType"];
        var Pattern=(swFeaturesToPatternType_e)(int)Arguments["FeaturesToPatternType"];
        var Cut=(swCreateSeedCutType_e)(int)Arguments["CreateSeedCutType"];
        var Selection=(ISelectionMgr)Document.SelectionManager;
        var Boundary=FillPatternSelections(Selection,16384);
        var Direction=FillPatternSelections(Selection,1);
        var Center=FillPatternSelections(Selection,3);
        var FeaturesToPattern=FillPatternSelections(Selection,4);
        var FacesToPattern=FillPatternSelections(Selection,5);
        var BodiesToPattern=FillPatternSelections(Selection,6);
        var Specs=Array(Op["selections"]).Select(MapValue).ToArray();
        bool NativeMarks=Specs.Any(Spec=>(int)Spec["mark"]==16384);
        int ExpectedBoundary=Specs.Count(Spec=>FillPatternMark((int)Spec["mark"],NativeMarks)==16384);
        Check(Boundary.Length>0 && Boundary.Length==ExpectedBoundary && Boundary.All(Entity=>Entity!=null),
            "Fill pattern boundary selection differs from the requested roster: expected "+ExpectedBoundary
            +", selected "+Boundary.Length);
        Check(Direction.Length<=1 && Center.Length<=1,"Fill pattern direction and seed center require single references");
        if(Direction.Length==0) {
            var Edge=FillPatternBoundaryDirection(Boundary);
            if(Edge!=null) {
                ReferenceSelect(Document,Edge,true,1);
                Direction=FillPatternSelections(Selection,1);
                Check(Direction.Length==1 && app.IsSame(Direction[0],Edge)==(int)swObjectEquality.swObjectSame,
                    "Select derived fill pattern direction edge");
                var SelectedBoundary=FillPatternSelections(Selection,16384);
                Check(SelectedBoundary.Length==Boundary.Length && Boundary.All(Entity=>SelectedBoundary.Any(
                    Selected=>app.IsSame(Entity,Selected)==(int)swObjectEquality.swObjectSame)),
                    "Fill pattern direction selection changed the boundary roster");
                programCalls.Add(Row("method","IEntity.Select4","mark",1,"boundary_direction_m",FilletEndpoints(Edge)));
            }
        }
        var Data=Manager.CreateDefinition((int)swFeatureNameID_e.swFmFillPattern) as IFillPatternFeatureData;
        Check(Data!=null,"Create fill pattern definition");
        programCalls.Add(Row("method","IFeatureManager.CreateDefinition","arguments",new[]{(int)swFeatureNameID_e.swFmFillPattern}));
        var Readback=MapValue(Op["readback"]);
        Action<string> SetProperty=Name=> {
            string PropertyName=Name=="FlipShapeDirection"?"SeedCutFlipShapeDirection":Name;
            var Property=typeof(IFillPatternFeatureData).GetProperty(PropertyName);
            object Value=InsertArgument(Arguments[Name],Property.PropertyType);
            if(Name=="StaggerAngle" && (double)Value==0 && !Readback.ContainsKey(Name) && !Readback.Values.Contains(Name)) {
                double Default=Data.StaggerAngle;
                Value=Default>0?Default:Math.PI/3;
            }
            Property.SetValue(Data,Value,null);
            programCalls.Add(Row("method","IFillPatternFeatureData."+PropertyName,"arguments",new[]{Value}));
        };
        foreach(string Name in new[]{"PatternLayoutType","LayoutSpacingType","FeaturesToPatternType"}) SetProperty(Name);
        var Properties=new List<string>{"Margins"};
        if(Layout==swPatternLayoutType_e.swPatternLayoutPerforation) {
            Properties.Add("InstanceSpacing");
            Properties.Add("StaggerAngle");
        } else {
            Properties.Add(Spacing==swPatternLayoutSpacingType_e.swPatternLayoutInstances?"NoOfInstances":"InstanceSpacing");
            Properties.Add("LoopSpacing");
            if(Layout==swPatternLayoutType_e.swPatternLayoutPolygon) Properties.Add("PatternLayoutPolygonSides");
        }
        if(Pattern==swFeaturesToPatternType_e.swFeaturesToPatternCreateSeedCut) {
            Properties.Add("CreateSeedCutType");
            Properties.Add("FlipShapeDirection");
            if(Cut==swCreateSeedCutType_e.swCreateSeedCutCircle) Properties.Add("Diameter");
            if(Cut==swCreateSeedCutType_e.swCreateSeedCutSquare || Cut==swCreateSeedCutType_e.swCreateSeedCutDiamond)
                Properties.Add("Dimension");
            if(Cut==swCreateSeedCutType_e.swCreateSeedCutDiamond) Properties.Add("Diagonal");
            if(Cut==swCreateSeedCutType_e.swCreateSeedCutPolygon)
                Properties.AddRange(new[]{"CreateSeedCutPolygonSides","OuterRadius","InnerRadius"});
            if(Cut!=swCreateSeedCutType_e.swCreateSeedCutCircle && Cut!=swCreateSeedCutType_e.swCreateSeedCutNone)
                Properties.Add("Rotation");
        }
        Data.PatternFillBoundaryArray=FillPatternDispatchArray(Boundary);
        programCalls.Add(Row("method","IFillPatternFeatureData.PatternFillBoundaryArray","boundary_count",Boundary.Length));
        if(Direction.Length!=0) {
            Data.PatternDirection=Direction.Single();
            programCalls.Add(Row("method","IFillPatternFeatureData.PatternDirection","selection_mark",1));
        }
        if(Pattern==swFeaturesToPatternType_e.swFeaturesToPatternCreateSeedCut) {
            if(Center.Length!=0) {
                Data.SeedFeatureCenter=Center.Single();
                programCalls.Add(Row("method","IFillPatternFeatureData.SeedFeatureCenter","selection_mark",3));
            }
        } else {
            Check(BodiesToPattern.Length==0 || (FeaturesToPattern.Length==0 && FacesToPattern.Length==0),
                "Fill pattern cannot mix body and feature/face seeds");
            if(BodiesToPattern.Length!=0) {
                Data.PatternElement=(int)swPatternElementSelection_e.swBodiesToPattern;
                Data.PatternBodyArray=FillPatternDispatchArray(BodiesToPattern);
                programCalls.Add(Row("method","IFillPatternFeatureData.PatternBodyArray","body_count",BodiesToPattern.Length));
            } else {
                Data.PatternElement=(int)swPatternElementSelection_e.swFeatureFaces;
                if(FeaturesToPattern.Length!=0) {
                    Data.PatternFeatureArray=FillPatternDispatchArray(FeaturesToPattern);
                    programCalls.Add(Row("method","IFillPatternFeatureData.PatternFeatureArray","feature_count",FeaturesToPattern.Length));
                }
                if(FacesToPattern.Length!=0) {
                    Data.PatternFaceArray=FillPatternDispatchArray(FacesToPattern);
                    programCalls.Add(Row("method","IFillPatternFeatureData.PatternFaceArray","face_count",FacesToPattern.Length));
                }
                Data.GeometryPattern=(bool)Arguments["GeometryPattern"];
            }
        }
        foreach(string Name in Properties) SetProperty(Name);
        programCalls.Add(Row("method","IFeatureManager.CreateFeature","arguments",new[]{"IFillPatternFeatureData"}));
        return Manager.CreateFeature(Data) as IFeature;
    }

    void FeatureInsertBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        var Seed=Program["seed"] as Dictionary<string,object>; var Op=MapValue(Program["operation"]);
        if(Seed!=null && TextValue(Seed,"kind")=="sheet") {
            SheetBaseBuild(Document,Row("operation",Seed));
            var Base=Features(Document).Single(Feature=>Feature.GetTypeName2()=="SMBaseFlange");
            Base.Name="InsertSheetSeed";
        }
        else if(Seed!=null) ProgramSeed(Document,Seed,"XY");
        if(Op.ContainsKey("setup"))
            foreach(var Step in Array(Op["setup"]).Select(MapValue)) InsertSetup(Document,Step);
        if(Program["profile"]!=null)
            ProgramProfile(Document,MapValue(Program["profile"]),"XY","InsertProfile",false);
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        Document.ClearSelection2(true);
        var Selections=Array(Op["selections"]).Select(MapValue).ToArray();
        bool FillPattern=TextValue(Op,"member")=="FeatureFillPattern";
        bool NativeFillPatternMarks=FillPattern && Selections.Any(Spec=>(int)Spec["mark"]==16384);
        for(int Index=0;Index<Selections.Length;Index++) {
            var Spec=Selections[Index];
            var Entity=InsertSelection(Document,Spec);
            var Body=Entity as IBody2;
            int Mark=(int)Spec["mark"];
            if(FillPattern) Mark=FillPatternMark(Mark,NativeFillPatternMarks);
            if(Body!=null) Check(Body.Select(Index>0,Mark),"Select feature insert body");
            else if(FillPattern) SelectFillPatternReference(Document,Entity,Index>0,Mark);
            else ReferenceSelect(Document,Entity,Index>0,Mark);
        }
        var Method=InsertMethod(Op); var Arguments=MapValue(Op["arguments"]);
        var Values=Method.GetParameters().Select(Parameter=>InsertArgument(Arguments[Parameter.Name],Parameter.ParameterType)).ToArray();
        object Receiver=Method.DeclaringType==typeof(IModelDoc2)?(object)Document:Document.FeatureManager;
        IFeature Result;
        if(FillPattern) Result=CreateFillPattern(Document,Op);
        else {
            programCalls.Add(Row("method",Method.DeclaringType.Name+"."+Method.Name,"arguments",Values));
            Result=Method.Invoke(Receiver,Values) as IFeature;
        }
        Document.ClearSelection2(true);
        Rebuild(Document);
        var Definition=InsertDefinition(Op);
        var Created=Features(Document).Where(Feature=>!Before.Contains(Feature.Name)).ToArray();
        var Matches=Created.Where(Feature=>Feature.GetTypeName2()==TextValue(Op,"type")
            && Definition.IsInstanceOfType(Feature.GetDefinition())).ToArray();
        Check(Matches.Length==1,"Inserted feature resolution requires one new "+TextValue(Op,"type")
            +" with definition "+Definition.Name+"; found "+Matches.Length
            +"; returned "+(Result==null?"null":Result.GetTypeName2())
            +"; created "+string.Join(",",Created.Select(Feature=>Feature.Name+":"+Feature.GetTypeName2()))
            +(FillPattern && Matches.Length!=1?"; calls "+Json.Serialize(programCalls):""));
        Result=Matches[0];
        Result.Name="RecipeFeature";
        if(FillPattern) {
            var Readback=MapValue(Op["readback"]);
            foreach(var Control in MapValue(Op["controls"])) {
                var Property=Definition.GetProperty((string)Control.Value);
                var Expected=Readback[Property.Name];
                double Requested=Convert.ToDouble(Expected is string?Arguments[(string)Expected]:Expected,CultureInfo.InvariantCulture);
                if(!DefinitionValueMatches(Requested,Property.GetValue(Result.GetDefinition(),null)))
                    FeatureInsertEdit(Document,Program,Control.Key,Requested*1000);
            }
        }
    }

    static IFeature InsertOwner(IModelDoc2 Document,Dictionary<string,object> Op)
    {
        var Feature=Features(Document).Single(Item=>Item.Name=="RecipeFeature");
        Check(Feature.GetTypeName2()==TextValue(Op,"type"),"Inserted definition owner type differs");
        return Feature;
    }

    static void FeatureInsertEdit(IModelDoc2 Document,Dictionary<string,object> Program,string Parameter,double Value)
    {
        var Op=MapValue(Program["operation"]); var Owner=InsertOwner(Document,Op);
        var Type=InsertDefinition(Op);
        var Property=Type.GetProperty(TextValue(MapValue(Op["controls"]),Parameter));
        var Access=Type.GetMethod("AccessSelections"); var Release=Type.GetMethod("ReleaseSelectionAccess");
        double Requested=Value/1000;
        if(Type==typeof(ILoftedBendsFeatureData) && Property.Name=="Thickness") {
            var Sheet=Features(Document).Single(Feature=>Feature.GetTypeName2()=="SheetMetal");
            EditSheetThickness(Document,Sheet,Owner,()=>Convert.ToDouble(Property.GetValue(Owner.GetDefinition(),null),
                CultureInfo.InvariantCulture),Requested);
            return;
        }
        EditDefinition<object>(Document,Owner,"Edit inserted feature "+Property.Name,
            (Data,Model,Component)=>(bool)Access.Invoke(Data,new object[]{Model,Component}),
            Data=>Release.Invoke(Data,null), Data=>Property.SetValue(Data,Requested,null),
            Data=>new[]{Property.GetValue(Data,null)},new object[]{Requested},
            editDriver:()=>EditDefinitionDimension(Document,new[]{Owner},"Edit inserted feature "+Property.Name,
                ()=>Convert.ToDouble(Property.GetValue(Owner.GetDefinition(),null),CultureInfo.InvariantCulture),
                Requested,Property.Name),readScalarWithoutSelections:true);
    }

    Dictionary<string,object> ProjectionOperands(IModelDoc2 doc,IProjectionCurveFeatureData data,
        IFeature source,IFace2 target,IFace2 opposite)
    {
        var selected=data.Sketch;
        var sketch=selected as ISketch;
        if(sketch==null && selected is IFeature)
            sketch=((IFeature)selected).GetSpecificFeature2() as ISketch;
        var expected=source.GetSpecificFeature2() as ISketch;
        Check(sketch!=null && expected!=null,"Missing projected source sketch");
        int count=data.GetFaceArrayCount();
        var faces=Array(data.FaceArray);
        Check(count==1 && faces.Length==count && faces[0] is IFace2,"Expected one projected target face");
        var face=(IFace2)faces[0];
        var owner=face.GetFeature() as IFeature;
        Check(owner!=null,"Missing projected target owner");
        var extension=doc.Extension;
        Func<IFace2,byte[]> reference=item=>{
            var bytes=extension.GetPersistReference3(item) as byte[];
            Check(bytes!=null && bytes.Length>0,"Missing projected face reference");
            return bytes;
        };
        var pick=reference(face);
        var cap=reference(target);
        var control=reference(opposite);
        int status;
        var resolved=extension.GetObjectByPersistReference3(pick,out status) as IFace2;
        Check(resolved!=null && status==0,"Unresolved projected face reference: "+status);
        return Row("source",source.Name,"sketch_self",app.IsSame(expected,expected),
            "sketch_match",app.IsSame(sketch,expected),"face_count",count,"face_owner",owner.Name,
            "face_normal",face.Normal,"face_self",app.IsSame(face,face),
            "face_match",app.IsSame(face,target),"face_opposite",app.IsSame(face,opposite),
            "persistent_match",extension.IsSamePersistentID(pick,cap),
            "persistent_opposite",extension.IsSamePersistentID(pick,control),
            "resolve_status",status,"resolved_match",app.IsSame(resolved,target));
    }

    Dictionary<string,object> ProjectionReading(IModelDoc2 doc,IFeature feature,Dictionary<string,object> op)
    {
        var selections=Array(op["selections"]).Select(MapValue).ToArray();
        var source=selections.Single(s=>TextValue(s,"kind")=="feature");
        var normal=InsertVector(selections.Single(s=>TextValue(s,"kind")=="face"),"normal");
        var data=NativeCast<IProjectionCurveFeatureData>(feature.GetDefinition());
        Check(data.AccessSelections(doc,null),"Access projected sketch and target face");
        try {
            return ProjectionOperands(doc,data,(IFeature)InsertSelection(doc,source),
                ReferenceFace(doc,normal),ReferenceFace(doc,normal.Select(v=>-v).ToArray()));
        } finally { data.ReleaseSelectionAccess(); }
    }

    Dictionary<string,object> FeatureInsertMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Op=MapValue(Program["operation"]); var Owner=InsertOwner(Document,Op);
        var Type=InsertDefinition(Op); var Data=Owner.GetDefinition();
        Check(Type.IsInstanceOfType(Data),"Inserted readback definition type differs");
        var Definition=MapValue(Op["readback"]).Keys.ToDictionary(Key=>Key,Key=>Type.GetProperty(Key).GetValue(Data,null));
        var projection=Type==typeof(IProjectionCurveFeatureData)?ProjectionReading(Document,Owner,Op):null;
        var Reading=Measure(Document,Label,false);
        if(projection!=null) Reading["projection_operands"]=projection;
        var Tree=Features(Document).Select(Feature=> {
            bool Warning;
            int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"error_code",Error,
                "warning",Warning,"suppressed",Feature.IsSuppressed(),
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray());
        }).ToArray();
        Reading["feature_tree"]=Tree;
        var Inserted=Tree.Single(Feature=>TextValue(Feature,"name")==Owner.Name);
        var FeatureReading=new Dictionary<string,object>(Inserted);
        FeatureReading["definition"]=Definition;
        Reading["inserted_feature"]=FeatureReading;
        var Part=(IPartDoc)Document;
        var Solids=Array(Part.GetBodies2((int)swBodyType_e.swSolidBody,false)).Cast<IBody2>().ToArray();
        var Surfaces=Array(Part.GetBodies2((int)swBodyType_e.swSheetBody,false)).Cast<IBody2>().ToArray();
        Reading["solid_face_counts"]=Solids.Select(Body=>Body.GetFaceCount()).ToArray();
        Reading["surface_face_counts"]=Surfaces.Select(Body=>Body.GetFaceCount()).ToArray();
        Reading["body_fault_count"]=Solids.Concat(Surfaces).Sum(Body=> {
            var Faults=Body.Check3;
            return Faults==null?0:Faults.Count;
        });
        Reading["parameter_bindings"]=MapValue(Op["controls"]).ToDictionary(Control=>Control.Key,Control=>(object)
            Row("owner","RecipeFeature","field","definition."+Control.Value,"value",Convert.ToDouble(Definition[(string)Control.Value])*1000));
        return Reading;
    }
}
