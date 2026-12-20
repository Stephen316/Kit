// SPDX-License-Identifier: MIT

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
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
        {"InsertCosmeticThread3",typeof(IFeatureManager)}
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
        foreach(var Read in Readback) {
            var Property=Definition.GetProperty(Read.Key);
            Check(Property!=null && Property.CanRead && Arguments.ContainsKey((string)Read.Value),"Unknown feature insert readback");
            InsertArgument(Arguments[(string)Read.Value],Property.PropertyType);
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
        switch(TextValue(Spec,"kind")) {
            case "face": return ReferenceFace(Document,InsertVector(Spec,"normal"));
            case "face_edge": return Array(ReferenceFace(Document,InsertVector(Spec,"normal")).GetEdges()).Cast<IEdge>().Single();
            case "edge": return ReferenceEdge(Document,InsertVector(Spec,"start_m"),InsertVector(Spec,"end_m"));
            case "feature": return Features(Document).Single(Feature=>Feature.Name==TextValue(Spec,"name"));
            default: throw new ArgumentException("Unknown feature insert selection");
        }
    }

    void FeatureInsertBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        var Seed=MapValue(Program["seed"]); var Op=MapValue(Program["operation"]);
        if(TextValue(Seed,"kind")=="sheet") {
            SheetBaseBuild(Document,Row("operation",Seed));
            var Base=Features(Document).Single(Feature=>Feature.GetTypeName2()=="SMBaseFlange");
            Base.Name="InsertSheetSeed";
        }
        else ProgramSeed(Document,Seed,"XY");
        if(Program["profile"]!=null)
            ProgramProfile(Document,MapValue(Program["profile"]),"XY","InsertProfile",false);
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        Document.ClearSelection2(true);
        var Selections=Array(Op["selections"]).Select(MapValue).ToArray();
        for(int Index=0;Index<Selections.Length;Index++) {
            var Spec=Selections[Index];
            ReferenceSelect(Document,InsertSelection(Document,Spec),Index>0,(int)Spec["mark"]);
        }
        var Method=InsertMethod(Op); var Arguments=MapValue(Op["arguments"]);
        var Values=Method.GetParameters().Select(Parameter=>InsertArgument(Arguments[Parameter.Name],Parameter.ParameterType)).ToArray();
        object Receiver=Method.DeclaringType==typeof(IModelDoc2)?(object)Document:Document.FeatureManager;
        programCalls.Add(Row("method",Method.DeclaringType.Name+"."+Method.Name,"arguments",Values));
        var Result=Method.Invoke(Receiver,Values) as IFeature;
        Document.ClearSelection2(true);
        Rebuild(Document);
        if(Method.ReturnType==typeof(void))
            Result=Features(Document).Single(Feature=>!Before.Contains(Feature.Name) && Feature.GetTypeName2()==TextValue(Op,"type"));
        Check(Result!=null && Result.GetTypeName2()==TextValue(Op,"type")
            && InsertDefinition(Op).IsInstanceOfType(Result.GetDefinition()),"Inserted feature differs from configured type");
        Result.Name="RecipeFeature";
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
        EditDefinition<object>(Document,Owner,"Edit inserted feature "+Property.Name,
            (Data,Model,Component)=>(bool)Access.Invoke(Data,new object[]{Model,Component}),
            Data=>Release.Invoke(Data,null), Data=>Property.SetValue(Data,Requested,null),
            Data=>new[]{Property.GetValue(Data,null)},new object[]{Requested});
    }

    Dictionary<string,object> FeatureInsertMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Op=MapValue(Program["operation"]); var Owner=InsertOwner(Document,Op);
        var Type=InsertDefinition(Op); var Data=Owner.GetDefinition();
        Check(Type.IsInstanceOfType(Data),"Inserted readback definition type differs");
        var Definition=MapValue(Op["readback"]).Keys.ToDictionary(Key=>Key,Key=>Type.GetProperty(Key).GetValue(Data,null));
        var Reading=Measure(Document,Label,false);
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
