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

public sealed partial class SolidWorksCapture
{
    static readonly Dictionary<string,string> FixedChamferPins=new Dictionary<string,string> {
        {"chamfer-distance-distance","f9954594b1331781940b35829f7d3ee59951aa2a92d0c6b3304b4bb7cf955c7f"},
        {"chamfer-vertex","1e2928e1ed2682b39b4aa11cb5bcd40fc22a525096f6cd111d9264267285e2db"},
        {"chamfer-offset-face","a2e9f55c8bf67850073cb515808177a60082b6cc6b7f038ec99614419bd4cbce"},
        {"chamfer-face-face","588a3dca0ee09101990f01ef0dabe30642ec646965a1af316722efb8db2e783c"},
        {"chamfer-distance-study-first","f1a8473ebee8bb1c82b04472c964043a7eea216b6002c93ce779f6d7dedf4e1c"},
        {"chamfer-distance-study-second","a315111164536f40bd925184cfa167485317e30d93f2056507b80ecf57b10d43"},
    };
    static bool IsFixedChamferProgram(Dictionary<string,object> Program)
    {
        object Value;
        return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="fixed_chamfer";
    }
    static void CheckFixedChamferProgram(Dictionary<string,object> Program,string Recipe,double Distance,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"};
        if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Value=>Value).SequenceEqual(Keys.OrderBy(Value=>Value)),"Invalid fixed chamfer program fields");
        string Pin; Check(FixedChamferPins.TryGetValue(Recipe,out Pin) && TextValue(Program,"recipe_sha256")==Pin,"Unbound fixed chamfer source");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        bool Face=Recipe=="chamfer-face-face" || Recipe=="chamfer-offset-face";
        bool Study=Recipe=="chamfer-distance-study-first" || Recipe=="chamfer-distance-study-second";
        Check(Program["schema"] is int && (int)Program["schema"]==1 && Seed.Count==2 && TextValue(Seed,"kind")=="block"
            && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd","Unbound block seed");
        Check(Profile.Count==2 && TextValue(Profile,"kind")=="block_seed" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==(Face?5:Study?6:4) && TextValue(Op,"kind")=="fixed_chamfer" && TextValue(Op,"method")==(Study?"distance-distance":Recipe.Substring(8))
            && TextValue(Op,"effect")=="removes" && TextValue(Op,"feature_name")=="RecipeFeature","Invalid fixed chamfer operation");
        if(Study) {
            var Pair=Array(Op["study_distances_mm"]);
            Check(Op.ContainsKey("capture_only") && Op["capture_only"] is bool && (bool)Op["capture_only"] && Pair.Length==2,"Invalid study marker");
            double A=Convert.ToDouble(Pair[0]), B=Convert.ToDouble(Pair[1]);
            Check((Recipe=="chamfer-distance-study-first" && A==4 && B==2) || (Recipe=="chamfer-distance-study-second" && A==3 && B==1),"Unapproved chamfer study pair");
        }
        var Bindings=MapValue(Program["bindings"]);
        if(Face) {
            Check(Distance>=.5 && Distance<=4 && NumberValue(Op,"distance_mm")==Distance && Bindings.Count==1,"Invalid face chamfer distance");
            var Binding=MapValue(Bindings["distance_mm"]);
            Check(Binding.Count==2 && TextValue(Binding,"owner")=="RecipeFeature" && TextValue(Binding,"field")=="face_chamfer.distance","Invalid face chamfer binding");
        } else Check(Bindings.Count==0,"Invalid fixed chamfer bindings");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Array(Program["variants"]).Length==0 && Edits.Length==(Face?1:0),"Invalid fixed chamfer edits");
        if(Face) {
            var Edit=MapValue(Edits[0]); var Params=MapValue(Edit["parameters"]); double Other=NumberValue(Edit,"value");
            Check(Edit.Count==4 && TextValue(Edit,"parameter")=="distance_mm" && Params.Count==1 && NumberValue(Params,"distance_mm")==Other && Other>=.5 && Other<=4 && Other!=Distance,"Invalid face chamfer edit");
            CheckFixedChamferProgram(MapValue(Edit["program"]),Recipe,Other,false);
        }
    }
    static void CheckFixedChamferCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]); string Recipe=TextValue(Case,"recipe");
        bool Face=Recipe=="chamfer-face-face" || Recipe=="chamfer-offset-face";
        Check(Params.Count==(Face?1:0) && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid fixed chamfer case scope");
        CheckFixedChamferProgram(MapValue(Options["program"]),Recipe,Face?NumberValue(Params,"distance_mm"):0,true);
    }
}
