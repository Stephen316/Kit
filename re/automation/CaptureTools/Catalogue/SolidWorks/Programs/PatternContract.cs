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
    static bool IsFeaturePatternProgram(Dictionary<string,object> Program)
    {
        object Value;
        return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="feature_pattern";
    }
    static void CheckFeaturePatternProgram(Dictionary<string,object> Program,string Recipe,double Count,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"};
        if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Value=>Value).SequenceEqual(Keys.OrderBy(Value=>Value)),"Invalid feature-pattern program fields");
        bool Linear=Recipe=="pattern-linear"; Check(Linear || Recipe=="pattern-circular","Unsupported feature-pattern recipe");
        Check((Linear && (Count==2 || Count==3)) || (!Linear && (Count==3 || Count==4)),"Invalid discrete pattern count");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==
            (Linear?"d220dc004c988262da12223bea6f50ca9777841a44db3643e1d16301d77d8f44":"5fa1095ede779e8c895d12d3004c7098d4635b32a6fc765fd7746f4236c2a961"),"Unbound feature-pattern source");
        Check(Seed.Count==2 && TextValue(Seed,"kind")== (Linear?"block":"cylinder") && TextValue(Seed,"source_sha256")==
            (Linear?"f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd":"cedfbf9eabcac564ec8966a1c9cde50bb31b30e44eaa442e9c95ce7dbcebbcc1"),"Unbound pattern seed");
        Check(Profile.Count==2 && TextValue(Profile,"kind")=="pattern_seed" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==5 && TextValue(Op,"kind")=="feature_pattern" && TextValue(Op,"method")== (Linear?"linear":"circular")
            && NumberValue(Op,"count")==Count && TextValue(Op,"effect")== (Linear?"adds":"removes") && TextValue(Op,"feature_name")=="RecipeFeature","Invalid pattern operation");
        var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["count"]);
        Check(Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="RecipeFeature" && TextValue(Binding,"field")=="count","Invalid pattern driver binding");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid pattern edits or variants");
        var Edit=MapValue(Edits[0]); double Other=Linear?(Count==2?3:2):(Count==3?4:3);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="count" && NumberValue(Edit,"value")==Other
            && MapValue(Edit["parameters"]).Count==1 && NumberValue(MapValue(Edit["parameters"]),"count")==Other,"Invalid pattern count edit");
        CheckFeaturePatternProgram(MapValue(Edit["program"]),Recipe,Other,false);
    }
    static void CheckFeaturePatternCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Params=MapValue(Case["parameters"]);
        Check(Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1
            && TextValue(Options,"variant")=="baseline","Invalid feature-pattern case scope");
        CheckFeaturePatternProgram(Program,TextValue(Case,"recipe"),NumberValue(Params,"count"),true);
    }
}
