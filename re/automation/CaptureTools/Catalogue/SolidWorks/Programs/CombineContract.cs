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
    static readonly Dictionary<string,string> CombinePins=new Dictionary<string,string> {
        {"combine-add","1cdf378ec79705cdeefba69d33fd14e1c7a4dbf9a65d9edf1a0204783ca14542"},
        {"combine-subtract","f82292aa7ec6db42e8da66c550160bad275d6d6ba9089821a9d27da12c8071db"},
        {"combine-common","37b43336f3006e870c9b2385d733231d5fdbb5c52ac352d906134408fd1fb6e3"},
    };
    static bool IsCombineProgram(Dictionary<string,object> Program)
    {
        object Value;
        return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="combine";
    }
    static void CheckCombineCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]);
        Check(Program.Keys.OrderBy(Value=>Value).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"}),"Invalid combine program fields");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe"), Pin;
        Check(CombinePins.TryGetValue(Recipe,out Pin) && TextValue(Program,"recipe_sha256")==Pin,"Unbound combine source");
        Check(Program["schema"] is int && (int)Program["schema"]==1 && Seed.Count==2 && TextValue(Seed,"kind")=="two_blocks"
          && TextValue(Seed,"source_sha256")=="59b4db1aa11959755126479d1349383df3dcea217ccdac2cdaaad6e9817047e8","Unbound two-block seed");
        Check(Profile.Count==2 && TextValue(Profile,"kind")=="two_blocks" && TextValue(Profile,"recipe")==Recipe
          && Op.Count==4 && TextValue(Op,"kind")=="combine" && TextValue(Op,"method")==Recipe.Substring(8)
          && TextValue(Op,"effect")=="removes" && TextValue(Op,"feature_name")=="RecipeFeature","Invalid combine operation");
        Check(MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0
          && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
          && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid combine case scope");
    }
}
