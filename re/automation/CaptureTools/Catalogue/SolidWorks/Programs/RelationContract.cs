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
    static readonly Dictionary<string,string> RelationPins=new Dictionary<string,string> {
        {"rel-coincident","486e356fcc935dc8de652bcf9ed3ac025373aecc6e5457192c5eb9a6423fe981"},
        {"rel-horizontal","262b1407b161f2053f566fe6729a0783400abbe5907081272160e20bab62ffdf"},
        {"rel-vertical","37f451a89c5a6f6eaca01a37cf448a935feb0281c1c4c83e46fcfef63e741e39"},
        {"rel-parallel","7a6bfd69e2b3b89bcc9a4a8ddb6e5cf30702280079335b092599117ef3296a07"},
        {"rel-perpendicular","79ba636bc76d3fc40272f0bb927337a2eb81d0a699c784b5f9bd92be2c91da45"},
        {"rel-tangent","653360b3fc290ceccc37ee3d9a11bb28bb47e2248756f4be619eae16dfca11c1"},
        {"rel-concentric","0dcc355ebe1025430327e2100a5dcf1e4ec772fa383bce7c110d8e8d24eb97ba"},
        {"rel-equal","cc4ff2c8b1d1980ca6e15716f3bfdf99ba74ba9b70c7a5fd4e9ce11a61018233"},
        {"rel-collinear","87e5f27e1931953fc13bb92c714fd934d7e9570387028b3d7bc6c3ce219b1194"},
        {"rel-midpoint","2fd28d5da6648cbbc86c57e6b01aa2e4031b9c697d512fd34a2e00641bef6c24"},
        {"rel-symmetric","dbc99a12dec124fc0842ba836db88a556678ba0e1ea53a5363759e966bfe80d8"},
        {"rel-fixed","f02918c45abc480c53e04697f267b092f8061351596a8e979c24d0970082b8a3"},
        {"rel-pierce","506b39f073cd538e8f0b588e2f972b6095ec2b656f1247a4f9c837ca43fd04d2"},
        {"rel-normal","272ce038b7301930b21bcce8ec7f2258bed1105ff5e8965cd6ecfac6e09f1921"},
        {"rel-equal-curvature","f27833c809162ba951ff736468f10e3e274a801fa399607aba56aa338131f1cb"},
        {"rel-along-axis","696e15d9b20e4b0eba4953486846768057cc5bdb7603cf9cd6155e2e452f64d8"},
    };
    static bool IsRelationProgram(Dictionary<string,object> Program)
    {
        object Value;
        return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sketch_relation";
    }
    static void CheckRelationProgram(Dictionary<string,object> Program,bool Complete=true)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"};
        if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Name=>Name).SequenceEqual(Keys.OrderBy(Name=>Name)),"Invalid relation program fields");
        Check(Program["schema"] is int && (int)Program["schema"]==1,"Invalid relation program schema or seed");
        var Profile=MapValue(Program["profile"]); var Operation=MapValue(Program["operation"]);
        string Recipe=TextValue(Profile,"recipe"); string Pin;
        Check(RelationPins.TryGetValue(Recipe,out Pin) && TextValue(Program,"recipe_sha256")==Pin,"Unbound relation recipe source");
        if(Recipe=="rel-normal") {
            var Seed=MapValue(Program["seed"]);
            Check(Seed.Count==4 && TextValue(Seed,"kind")=="block" && NumberValue(Seed,"width_mm").Equals(40.0)
                && NumberValue(Seed,"depth_mm").Equals(20.0) && NumberValue(Seed,"height_mm").Equals(10.0),"Normal relation seed differs");
        } else Check(Program["seed"]==null,"Standalone relation cannot contain a seed");
        Check(Profile.Count==5 && TextValue(Profile,"kind")=="relation_geometry" && TextValue(Profile,"support")=="plane"
            && Array(Profile["origin_mm"]).Select(Convert.ToDouble).SequenceEqual(new[]{0.0,0.0,0.0})
            && MapValue(Profile["parameters"]).Count==0 && MapValue(Program["bindings"]).Count==0,"Invalid relation controls");
        Check(Operation.Count==3 && TextValue(Operation,"kind")=="sketch_relation" && TextValue(Operation,"effect")==
            (Recipe=="rel-normal"?"keeps":"none") && TextValue(Operation,"feature_name")=="RecipeProfile","Invalid relation operation");
        if(!Complete) return;
        Check(Array(Program["edits"]).Length==0,"Written relation recipes have no driving edits");
        var Variants=Array(Program["variants"]);
        Check(Variants.Length<=1,"Unexpected relation variants");
        foreach(var Variant in Variants.Select(MapValue)) {
            var Options=MapValue(Variant["options"]); var Nested=MapValue(Variant["program"]);
            Check(Variant.Count==4 && TextValue(Variant,"name")=="units-inch" && MapValue(Variant["parameters"]).Count==0
                && Options.Count==3 && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1
                && TextValue(Options,"variant")=="units-inch","Invalid relation unit variant");
            CheckRelationProgram(Nested,false);
            Check(TextValue(MapValue(Nested["profile"]),"recipe")==Recipe,"Relation variant changes recipe");
        }
    }
    static void CheckRelationCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]);
        CheckRelationProgram(Program);
        Check(Array(Program["variants"]).Length==(TextValue(Options,"variant")=="baseline"?1:0),"Missing relation unit variant challenge");
        Check(Options.Count==4 && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1
            && new[]{"baseline","units-inch"}.Contains(TextValue(Options,"variant")) && MapValue(Case["parameters"]).Count==0
            && TextValue(Case,"recipe")==TextValue(MapValue(Program["profile"]),"recipe"),"Invalid relation case identity or options");
    }
}
