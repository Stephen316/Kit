// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    static readonly Dictionary<string,string> ReferencePins=new Dictionary<string,string> {
        {"plane-coincident","75399a391058c4e17186e98f8c221e80495e37d61c11a3504c3c83feec8025d1"},
        {"plane-offset","9ca62380bd3518a7312a4640eb72252957c9846595ba2886b1f3c9cef828e8db"},
        {"plane-mid","28d8ef4c9cc618417092655f07a979638fa618990b6ecbf317982ebeaae7a28d"},
        {"plane-angle","6731daa1e1f43be79a14bfd54966758f9b21b42dac79b1ab3c1aa23236f1ce7f"},
        {"plane-parallel","aa5ff9865fa712793c4075bf40245345fae0b67bb6159c0d214572a6be2e0acb"},
        {"plane-perpendicular","8c8e7e77b5374fa65fbe2d0f83177d52eb3e02b4f4658080eff423cb407018da"},
        {"plane-tangent","63bc9cbe98164b918868a5aa15afc30c4be6bd4319d370cd1ab1156d41ab0722"},
        {"plane-projected","fc5bbf70c9478500372c772b1e0bfa9c12311a11c7e67fda1d962144a0fb5490"},
        {"plane-view","f36feb53a800c05ee83c79eed7e3061b11cff8ece1476b6f53a362c83fac4c0a"},
        {"ref-plane-three-points","d39fc3c8967e58f6c0dc42b9df6983542eeefecba2b40abe515efabb735a73ee"},
        {"ref-axis","fff7828882453a022574d42d4387bac9428cfa17fff80059d2e85e82ac829fd7"},
        {"ref-point","d2f36d17c6847651a6ff00f8ab0939099daca81dba50aa9edaa532274bbc5844"},
        {"ref-csys","69a8b3d47b3c7bcf769f4966ce79154bd3562da48d5720250c37e584bf54e09f"},
        {"ref-bounding-box","eff78600fc7fbc6bc4bc2c44b4a8716e8e924e4725ea9b0014e49fcf852a84e1"},
        {"ref-mate-reference","22e652251b8a772f08e9e7b64304bb7a8b0c0de2097900a2142463fd2889037e"}
    };
    static bool IsReferenceProgram(Dictionary<string,object> Program)
    {
        object Value;
        return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="reference";
    }
    static Dictionary<string,object> ReferenceProgramCase(Dictionary<string,object> Program)
    {
        var Profile=MapValue(Program["profile"]);
        var Params=new Dictionary<string,object>(MapValue(Program["seed"]));
        foreach(var Param in MapValue(Profile["parameters"])) Params.Add(Param.Key,Param.Value);
        return Row("recipe",TextValue(Profile,"recipe"),"parameters",Params);
    }
    static void CheckReferenceProgram(Dictionary<string,object> Program,bool Full=true)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"};
        if(Full) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Name=>Name).SequenceEqual(Keys.OrderBy(Name=>Name)),"Invalid reference program fields");
        Check(Program["schema"] is int && (int)Program["schema"]==1,"Invalid reference schema");
        var Profile=MapValue(Program["profile"]); var Operation=MapValue(Program["operation"]);
        Check(Profile.Count==5 && TextValue(Profile,"kind")=="reference_geometry" && TextValue(Profile,"support")=="plane"
            && Array(Profile["origin_mm"]).Select(Convert.ToDouble).SequenceEqual(new[]{0.0,0.0,0.0}),"Invalid reference profile");
        string Recipe=TextValue(Profile,"recipe");
        string Pin;
        Check(ReferencePins.TryGetValue(Recipe,out Pin) && TextValue(Program,"recipe_sha256")==Pin,"Unbound reference recipe source");
        Check(Operation.Count==3 && TextValue(Operation,"kind")=="reference" && TextValue(Operation,"effect")=="keeps"
            && TextValue(Operation,"feature_name")=="RecipeFeature","Invalid reference operation");
        var Seed=MapValue(Program["seed"]); bool Cylinder=Recipe=="plane-tangent" || Recipe=="plane-projected";
        var SeedNames=Cylinder?new[]{"seed_radius_mm","seed_height_mm"}:new[]{"seed_width_mm","seed_depth_mm","seed_height_mm"};
        Check(Seed.Keys.OrderBy(Name=>Name).SequenceEqual(SeedNames.OrderBy(Name=>Name)),"Invalid reference seed fields");
        foreach(string Name in SeedNames) Check(NumberValue(Seed,Name).Equals(Name=="seed_width_mm"?40.0:Name=="seed_depth_mm"?20.0:10.0),"Reference seed differs from written recipe");
        var Params=MapValue(Profile["parameters"]); var Bindings=MapValue(Program["bindings"]);
        var Names=Recipe=="plane-offset"?new[]{"offset_mm"}:Recipe=="plane-angle"?new[]{"angle_deg"}:new string[0];
        Check(Params.Keys.OrderBy(Name=>Name).SequenceEqual(Names) && Bindings.Keys.OrderBy(Name=>Name).SequenceEqual(Names),"Invalid reference driving control roster");
        foreach(string Name in Names) {
            double Value=NumberValue(Params,Name); var Binding=MapValue(Bindings[Name]);
            Check(Value>=(Name=="offset_mm"?.0001:.01) && Value<=(Name=="offset_mm"?1000:179.99),"Reference driver outside bounded domain");
            Check(Binding.Count==2 && TextValue(Binding,"owner")=="RecipeFeature" && TextValue(Binding,"field")=="reference."+Name,"Invalid reference driving owner");
        }
        if(!Full) return;
        var Edits=Array(Program["edits"]).Select(MapValue).ToArray();
        Check(Edits.Length==Names.Length,"Reference program omits independent edits");
        foreach(var Edit in Edits) {
            Check(Edit.Count==4 && Names.Contains(TextValue(Edit,"parameter")),"Invalid reference edit roster");
            string Name=TextValue(Edit,"parameter"); var Child=MapValue(Edit["program"]); CheckReferenceProgram(Child,false);
            var Changed=MapValue(MapValue(Child["profile"])["parameters"]); var Declared=MapValue(Edit["parameters"]);
            Check(TextValue(MapValue(Child["profile"]),"recipe")==Recipe && Declared.Count==1 && NumberValue(Changed,Name).Equals(NumberValue(Edit,"value"))
                && NumberValue(Declared,Name).Equals(NumberValue(Edit,"value")) && !NumberValue(Edit,"value").Equals(NumberValue(Params,Name)),"Reference edit program differs from its driving challenge");
        }
        var Variants=Array(Program["variants"]).Select(MapValue).ToArray(); Check(Variants.Length<=1,"Invalid reference variants");
        foreach(var Variant in Variants) {
            Check(Variant.Count==4 && TextValue(Variant,"name")=="units-inch","Unsupported reference variation");
            var Child=MapValue(Variant["program"]); CheckReferenceProgram(Child,false);
            Check(TextValue(MapValue(Child["profile"]),"recipe")==Recipe,"Reference unit variation changed recipe");
            var Changed=MapValue(MapValue(Child["profile"])["parameters"]);
            foreach(var Param in Params) Check(NumberValue(Changed,Param.Key).Equals(NumberValue(Params,Param.Key)),"Reference unit variation changed geometry");
            var Options=MapValue(Variant["options"]); Check(Options.Count==3 && TextValue(Options,"basis")=="XY" && Options["direction"] is int
                && (int)Options["direction"]==1 && TextValue(Options,"variant")=="units-inch","Invalid reference unit options");
            var Declared=MapValue(Variant["parameters"]); Check(Declared.Count==Params.Count,"Reference unit parameters differ");
            foreach(var Param in Params) Check(NumberValue(Declared,Param.Key).Equals(NumberValue(Params,Param.Key)),"Reference unit variation changed driver");
        }
    }
    static void CheckReferenceCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); CheckReferenceProgram(Program);
        Check(Options.Count==4 && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1
            && new[]{"baseline","units-inch"}.Contains(TextValue(Options,"variant")),"Unsupported reference options");
        var Profile=MapValue(Program["profile"]); var Params=MapValue(Case["parameters"]); var Compiled=MapValue(Profile["parameters"]);
        Check(TextValue(Case,"recipe")==TextValue(Profile,"recipe") && Params.Count==Compiled.Count,"Reference case identity differs");
        foreach(var Param in Compiled) Check(NumberValue(Params,Param.Key).Equals(NumberValue(Compiled,Param.Key)),"Reference driver differs from its program");
        Check(Array(Program["variants"]).Length==(TextValue(Options,"variant")=="baseline"?1:0),"Reference unit variation roster differs");
    }
}
