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
    static readonly Dictionary<string,string> FixedFilletPins=new Dictionary<string,string> {
        {"fillet-face","2957cca10799db61ee69333296c0f9c97414b74410ed742c320695264f940299"},
        {"fillet-full-round","8de61702bfc71a6e43e09a3baeebe47eb8af03849c359cffdefb02c30cce332f"},
        {"fillet-asymmetric","fbe0993ef43205afeaade2d8fc0741a4cdf2698e673d60509f6f4612810e8650"},
    };
    static bool IsFixedFilletProgram(Dictionary<string,object> Program)
    {
        object Value;
        return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="fixed_fillet";
    }
    static void CheckFixedFilletCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]);
        Check(Program.Keys.OrderBy(Value=>Value).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"}),"Invalid fixed fillet program fields");
        string Recipe=TextValue(Case,"recipe"), Pin;
        Check(FixedFilletPins.TryGetValue(Recipe,out Pin) && TextValue(Program,"recipe_sha256")==Pin,"Unbound fixed fillet source");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(Program["schema"] is int && (int)Program["schema"]==1 && Seed.Count==2 && TextValue(Seed,"kind")=="block"
            && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd","Unbound block seed");
        Check(Profile.Count==2 && TextValue(Profile,"kind")=="block_seed" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")=="fixed_fillet" && TextValue(Op,"method")==Recipe.Substring(7)
            && TextValue(Op,"effect")=="removes" && TextValue(Op,"feature_name")=="RecipeFeature","Invalid fixed fillet operation");
        Check(MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0
          && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
          && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid fixed fillet case scope");
    }
}
