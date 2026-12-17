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
    static bool IsBodyOpsProgram(Dictionary<string,object> Program)
    {
        object Value;
        return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="body_operation";
    }
    static void CheckBodyOpsCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]);
        Check(Program.Keys.OrderBy(Value=>Value).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"}),"Invalid body-operation program fields");
        string Recipe=TextValue(Case,"recipe"); bool Delete=Recipe=="delete-body";
        bool Split=Recipe=="split-body";
        Check(Delete || Split || Recipe=="copy-body","Unsupported body operation recipe");
        string Pin=Split?"0d58df03d9d0def503825963a410ea77c8d72a552a93929d6d96aded945b1fbf":Delete?"d83e26cdaa80e54bfd7adc4160a5c0452be49177a4afeb9efe01ae22fbc3f37e":"5b281808c9c533fcac920a997fc7f3b0b0774463a05f9d4c0dfa2dcc45652f34";
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Operation=MapValue(Program["operation"]);
        Check(Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin,"Unbound body recipe");
        Check(Seed.Count==2 && TextValue(Seed,"kind")== (Delete?"two_blocks":"block") && TextValue(Seed,"source_sha256")==
            (Delete?"59b4db1aa11959755126479d1349383df3dcea217ccdac2cdaaad6e9817047e8":"f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"),"Unbound body seed");
        if(Split) {
            var Params=MapValue(Case["parameters"]); var Bindings=MapValue(Program["bindings"]);
            double Position=NumberValue(Params,"split_x_mm");
            Check(Params.Count==1 && Position>=5 && Position<=35 && Profile.Count==3 && NumberValue(Profile,"split_x_mm").Equals(Position)
                && TextValue(Profile,"kind")=="body_seed" && TextValue(Profile,"recipe")==Recipe && Operation.Count==4
                && TextValue(Operation,"kind")=="body_operation" && TextValue(Operation,"method")=="split"
                && TextValue(Operation,"effect")=="keeps" && TextValue(Operation,"feature_name")=="RecipeFeature", "Invalid split program");
            var Binding=MapValue(Bindings["split_x_mm"]);
            Check(Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="SplitPlane" && TextValue(Binding,"field")=="split_x_mm"
                && Array(Program["edits"]).Length==1 && Array(Program["variants"]).Length==0 && Options.Count==4
                && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline", "Invalid split scope");
            return;
        }
        Check(Profile.Count==2 && TextValue(Profile,"kind")=="body_seed" && TextValue(Profile,"recipe")==Recipe && Operation.Count==4
            && TextValue(Operation,"kind")=="body_operation" && TextValue(Operation,"method")== (Delete?"delete":"copy")
            && TextValue(Operation,"effect")== (Delete?"removes":"adds") && TextValue(Operation,"feature_name")=="RecipeFeature","Invalid body operation");
        Check(MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0
          && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
          && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid body case scope");
    }
}
