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
    static readonly Dictionary<string,string[]> SketchParameters=new Dictionary<string,string[]> {
        {"sk-rectangle-circles-independent",new string[0]},
        {"sk-rectangle-circles-lines",new string[0]},
        {"sk-mirror",new string[0]},
        {"sk-dynamic-mirror",new string[0]},
        {"sk-linear-pattern",new[]{"spacing_mm"}},
        {"sketch-3d",new string[0]},
        {"spline",new string[0]},
        {"sketch-planar",new[]{"base_mm","height_mm"}},
        {"sk-segment",new string[0]},
        {"sk-circular-pattern",new string[0]},
        {"sk-path",new string[0]},
        {"sk-chamfer",new string[0]},
        {"sk-fillet",new[]{"radius_mm"}},
        {"sk-trim",new string[0]},
        {"sk-extend",new string[0]},
        {"sk-split",new string[0]},
        {"sk-move",new string[0]},
        {"sk-copy",new string[0]},
        {"sk-rotate",new string[0]},
        {"sk-scale",new string[0]},
        {"dim-arc-length",new[]{"arc_length_mm"}},
        {"dim-ordinate",new string[0]},
        {"dim-driven",new[]{"width_mm","height_mm"}},
        {"dim-linked",new[]{"len_mm"}},
        {"dim-tolerance",new string[0]},
        {"dim-angular",new[]{"angle_deg"}},
        {"dim-radius",new[]{"radius_mm"}},
        {"ellipse",new[]{"major_mm","minor_mm"}},
        {"partial-ellipse",new string[0]},
        {"partial-ellipse-major",new string[0]},
        {"partial-ellipse-seam",new string[0]},
        {"parabola-focus-3",new string[0]},
        {"parabola-focus-7",new string[0]},
        {"parabola",new string[0]},
        {"straight-slot",new[]{"width_mm"}},
        {"centerpoint-straight-slot-width",new[]{"width_mm"}},
        {"centerpoint-straight-slot",new string[0]},
        {"three-point-arc-slot",new string[0]},
        {"centerpoint-arc-slot",new string[0]},
        {"center-rectangle",new[]{"width_mm","height_mm"}},
        {"polygon",new[]{"diameter_mm"}},
        {"line",new[]{"length_mm"}},
        {"midpoint-line",new[]{"length_mm"}},
        {"sketch-point",new[]{"x_mm","y_mm"}},
        {"centerpoint-arc",new[]{"radius_mm"}},
        {"centerline",new string[0]},
        {"sketch-open",new string[0]},
        {"sketch-closed",new string[0]},
        {"sketch-multi",new string[0]},
        {"sketch-construction",new string[0]},
        {"three-point-corner-rectangle",new string[0]},
        {"three-point-center-rectangle",new string[0]},
        {"parallelogram-width",new[]{"width_mm"}},
        {"parallelogram",new string[0]},
        {"perimeter-circle-radius",new[]{"radius_mm"}},
        {"perimeter-circle",new string[0]},
        {"three-point-arc",new string[0]},
        {"tangent-arc",new string[0]},
    };
    static readonly Dictionary<string,string> SketchPins=new Dictionary<string,string> {
        {"sk-rectangle-circles-independent","b4516466d060b83d417506d13e248c33840dc5dd1f0a0a6904c7ce2d97a9b9af"},
        {"sk-rectangle-circles-lines","66d6f1df5fa3520e009040b3ba6a9a7af28b23f9535532cca5c02d078af02767"},
        {"sk-mirror","bd0a492cc37c67230d9a546b9a4ac9b9eaa0e16573c67db339e5081f6d196009"},
        {"sk-dynamic-mirror","9e0183c6a4c1265d97eb08f4273a51a71d67e6e3277b8f2902a9c8058ceaa53d"},
        {"sk-linear-pattern","ff576c169549e2948e9a2e91c4b1bd3191226e7fad86e99d5b151bc93dad6068"},
        {"sketch-3d","af909469586ea65ea6ff6877c452520a41e416355e4af1e73f6afbdd1b898e01"},
        {"spline","2419f6280c3e729dd71da8e64d256246be9b95f4cd82afce7ad944c67bdd1869"},
        {"sketch-planar","8f909cff9ec1b4d2922390a07fc0cf1e3563d9e2ae41fb3cab06c32b6383dbef"},
        {"sk-segment","4583b88e82c9015605a21b00694b619af247fa4d7b379ce8ef34a0bb98424a7d"},
        {"sk-circular-pattern","529ed9495504b57a23ce031615270a829a8c91967833bf46e85070617e4fb406"},
        {"sk-path","1b0235ed9d57bd855ee7ce32ae6f8fcffb1afa294f3ee157b3431a6655df8434"},
        {"sk-chamfer","af9d02c181a0bdf23f333e8f4a93bd1d820200e96fd19f40b8351b8c74190462"},
        {"sk-fillet","232a5df4997756ab600419d6734cdd5d2bcff9069d8de6fbc5eebca5b54fb231"},
        {"sk-trim","637dd33c1e8d0770d6efc555dc19c21a0b5d697d7b2eed37d4ab3424e2e42055"},
        {"sk-extend","a19332a18e6c301a17491e82a1b4491a1dad592d5606b831d754c579514ba3b1"},
        {"sk-split","73e5b65829313d0212bf3a2f314173fc5c1a22031ffc8f72a43d8c0ff9f23293"},
        {"sk-move","8c68e1f906cf3f98d311e53ec340d776dd328fa4ce2ed11a95f8468805625a9b"},
        {"sk-copy","dbc842c5c11e4c491d98e7145f8983ccb5df1ba7c0d9b1599cd19c82bd53a55e"},
        {"sk-rotate","5c1f59d7609159df7c4b2dce105880e6196a38dba37167a36d6acea63c9120f6"},
        {"sk-scale","5e272236d1875972650193785784733605ebca9a1b6be799388487f6e8dbe097"},
        {"dim-arc-length","4aa86a7d29ed573452ccaf37586e21a290b73d3fe5a730f7d11412459dd7faac"},
        {"dim-ordinate","4c08f99639c2e146e89930d8206d75ac3893d6254c2c14b382b113b7c4b2c588"},
        {"dim-driven","aea679f71fa4383fd0a6a082e22754a6e1e485827726bca5ebb00ddd00b011da"},
        {"dim-linked","d5a07ed8c0367e4a0171f8053adefdab55800c3a8726d9464e8b36393e3b6d0f"},
        {"dim-tolerance","4b0db04791540c838b8e51f338b1ecc9671a11734fae0e3ae1d55a39b0407c06"},
        {"dim-angular","95261e4d699eb2d376140b1f38d4b6e07627d94879898164f531c9e328e5baa5"},
        {"dim-radius","785de4d08d86d92b2e49176f98fbbf07df463b14521b3058386e33b818101872"},
        {"ellipse","0bbab1ced3578ac30be7afd1bf7a774da184c5ae0fc8d88d48f5a812fa4998e8"},
        {"partial-ellipse","300e421c9ffbd78058a044339e8e259a1d5d787c0521229e61da33934b7a2808"},
        {"partial-ellipse-major","058e335957594e9d55ec760c2f4c19a35202f3dccf485e17fd65095bdbd12b5d"},
        {"partial-ellipse-seam","b40e9c31d5c8c45297cb13c94d96f67019f49b7e66d9829ead39c518aef457f2"},
        {"parabola-focus-3","87b564d9e566b02162cd02e512d0292775a87bfa7a386fb8dd1828a1a4c28657"},
        {"parabola-focus-7","4d241e833d5b4fdcd8714e63d96c81c729c20031e807d88a36ca3227f24dda4d"},
        {"parabola","76a8752669f3add96884e4dff9bc1d352653325d9e16f74584c4991bada9ca48"},
        {"straight-slot","639bf137da45b4f07f4732aed788a689ad55ea84705e9863da36157e3610d595"},
        {"centerpoint-straight-slot-width","1a772ca592bcfed22a86cf2774681bb80d6bd227f5d22953221d91c321d7e809"},
        {"centerpoint-straight-slot","87c89dff20d7560cdb1d1d1c2e86e70c0c35079b0fe353e8c30a821d27b3a4f3"},
        {"three-point-arc-slot","77702805266ac0ef821feaa49b5b0a8dfeb5b89d8fb4a9c46105abeaa0bd5833"},
        {"centerpoint-arc-slot","e8dfb35685c13525a567223a9f5e5e6015f8f76cd424973187c881e734d6b98f"},
        {"center-rectangle","d0ebd83fd10627069b2508af2019434f3a5afafe9eb8fac59e08fff4bf7b5f9d"},
        {"polygon","38f2758a053b031210ebcaf6674d90552a6d782827eb447cf0324b416fe78633"},
        {"line","4a83e501e289c2a2e1a51cfd475bdd8a1ad57b3d6bf4e3470cf27c14adef2194"},
        {"midpoint-line","270a043270c77a27f0e986cbad7562314809973f2c70b1d878efee77626110f7"},
        {"sketch-point","6e819d1205072d21e68b224d8d3dd1a41b34051d8900a9f8f0e6846a05f6277d"},
        {"centerpoint-arc","949b19b29bc19c82385f7947a4f2db11e809d6a79ae42bdaf650bf62ae3568d5"},
        {"centerline","23f7d7cbeeda84c560db37da4bc763aa00d23785a93cefef1e9f3bd46215bd89"},
        {"sketch-open","cee4088fc4eb12ef12037d5a3031b8c1012ff2a2a76dd58aa2955d548e4a3c53"},
        {"sketch-closed","f245375ce57697d0c95ec9be2c4ce445dcf5fc30309aba63b623ec10b150b73b"},
        {"sketch-multi","428bd676abe1de8e3b0d374e5f748cd6191c018c036364401632bf0e41245320"},
        {"sketch-construction","ef4ccaf74962bcc1d1a046055191ca3c3ec7c68f6d4a5c433446ed87cd6452ca"},
        {"three-point-corner-rectangle","bddcfde9df356ca5dde23d670291e8d355d7b7d32159a6d06e7a198355640db2"},
        {"three-point-center-rectangle","9a5fe5b0e58165f484300edac32e53bed166b09dfb56fefc895bcb95506e0656"},
        {"parallelogram-width","43bd968675b0434bf74680f3044409909b32394941007ce9cdf19cbd1d32a80a"},
        {"parallelogram","e9dc9421ec7c226717f45e224eb7c2482213848c64c071318228500067b7b44e"},
        {"perimeter-circle-radius","2f2c3275506bbf05df017d3b80cfae99f38b5b28fda8dd64777845b609a5b2d5"},
        {"perimeter-circle","573fba4822cb84c2e285901695d4e108a7d573bda9100298847481779fc07c31"},
        {"three-point-arc","8b6cd466fa524f004fd74b572e32f6b310c8765fcd71be82f66966d11624ffb0"},
        {"tangent-arc","dca4cafd702db9ade71c39d236e13222868b7f39181b9262fdb6251489a1c893"},
    };
    static bool IsSketchProgram(Dictionary<string,object> Program)
    {
        object Value;
        return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sketch";
    }
    static void CheckSketchProgram(Dictionary<string,object> Program)
    {
        Check(Program.Keys.OrderBy(Name=>Name).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"}),"Invalid sketch program fields");
        Check(Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null,"Invalid standalone sketch schema or seed");
        var Profile=MapValue(Program["profile"]); var Operation=MapValue(Program["operation"]);
        string Recipe=TextValue(Profile,"recipe"); string[] Names;
        Check(Profile.Count==(Profile.ContainsKey("fixed_focus_mm") || Profile.ContainsKey("fixed_ellipse_angles_deg")?6:5) && TextValue(Profile,"kind")=="sketch_geometry" && TextValue(Profile,"support")== (Recipe=="sketch-3d"?"space":"plane")
            && Array(Profile["origin_mm"]).Select(Convert.ToDouble).SequenceEqual(new[]{0.0,0.0,0.0}),"Invalid standalone sketch support");
        Check(SketchParameters.TryGetValue(Recipe,out Names) && TextValue(Program,"recipe_sha256")==SketchPins[Recipe],"Unbound standalone sketch recipe source");
        if(Profile.ContainsKey("fixed_ellipse_angles_deg")) {
            var Angles=Array(Profile["fixed_ellipse_angles_deg"]);
            var Expected=Recipe=="partial-ellipse-major"?new[]{0.0,270.0}:Recipe=="partial-ellipse-seam"?new[]{315.0,45.0}:new double[0];
            Check(Expected.Length==2 && Names.Length==0 && Angles.Length==Expected.Length
                && Angles.All(Angle=>Angle is int || Angle is double)
                && Angles.Select(Convert.ToDouble).SequenceEqual(Expected),"Invalid fixed ellipse angles");
        } else Check(Recipe!="partial-ellipse-major" && Recipe!="partial-ellipse-seam","Missing fixed ellipse angles");
        double? ExpectedFocus=Recipe=="parabola-focus-3"?3.0:Recipe=="parabola-focus-7"?7.0:(double?)null;
        Check(Profile.ContainsKey("fixed_focus_mm")==ExpectedFocus.HasValue,"Unexpected or missing fixed parabola focus");
        if(ExpectedFocus.HasValue)
            Check(NumberValue(Profile,"fixed_focus_mm")==ExpectedFocus.Value,"Invalid fixed parabola focus");
        Check(Operation.Count==3 && TextValue(Operation,"kind")=="sketch" && TextValue(Operation,"effect")=="none"
            && TextValue(Operation,"feature_name")=="RecipeProfile","Invalid standalone sketch operation");
        var Params=MapValue(Profile["parameters"]); var Bindings=MapValue(Program["bindings"]);
        Check(Params.Keys.OrderBy(Name=>Name).SequenceEqual(Names.OrderBy(Name=>Name)) && Bindings.Keys.OrderBy(Name=>Name).SequenceEqual(Names.OrderBy(Name=>Name)),"Invalid sketch driving control roster");
        foreach(string Name in Names) {
            double Value=NumberValue(Params,Name); var Binding=MapValue(Bindings[Name]);
            Check(Value>=1 && Value<=1000 && Binding.Count==2 && TextValue(Binding,"owner")=="RecipeProfile" && TextValue(Binding,"field")=="profile."+Name,"Invalid sketch driver binding or domain");
        }
        if(Recipe=="sk-linear-pattern") Check(NumberValue(Params,"spacing_mm")>=5 && NumberValue(Params,"spacing_mm")<=100,"Linear pattern spacing outside supported domain");
        if(Recipe=="sk-fillet") Check(NumberValue(Params,"radius_mm")<=9,"Sketch fillet radius exceeds supported domain");
        if(Recipe=="dim-arc-length") Check(NumberValue(Params,"arc_length_mm")<=60,"Arc-length exceeds supported sweep");
        if(Recipe=="dim-angular") Check(NumberValue(Params,"angle_deg")<=179,"Angular dimension exceeds supported range");
        if(Recipe=="parallelogram-width") Check(NumberValue(Params,"width_mm")>=10 && NumberValue(Params,"width_mm")<=60,"Parallelogram width outside supported domain");
        if(Recipe=="centerpoint-straight-slot-width") Check(NumberValue(Params,"width_mm")>=2 && NumberValue(Params,"width_mm")<=20,"Centerpoint slot width outside supported domain");
        if(Recipe=="perimeter-circle-radius") Check(NumberValue(Params,"radius_mm")>=2 && NumberValue(Params,"radius_mm")<=40,"Circle radius outside supported domain");
        if(Recipe=="ellipse") Check(NumberValue(Params,"minor_mm")<NumberValue(Params,"major_mm"),"Ellipse axes must remain strictly ordered");
        Check(Array(Program["edits"]).Length==Names.Length,"Sketch program omits independent edits");
        Check(Array(Program["variants"]).Length<=1,"Sketch program has unexpected variants");
    }
    static void CheckSketchCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]);
        CheckSketchProgram(Program);
        Check(Options.Count==4 && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1
            && new[]{"baseline","units-inch"}.Contains(TextValue(Options,"variant")),"Unsupported standalone sketch options");
        var Profile=MapValue(Program["profile"]); var Params=MapValue(Case["parameters"]); var Compiled=MapValue(Profile["parameters"]);
        Check(TextValue(Case,"recipe")==TextValue(Profile,"recipe") && Params.Count==Compiled.Count,"Sketch case identity or controls differ");
        foreach(var Param in Compiled) Check(NumberValue(Params,Param.Key).Equals(NumberValue(Compiled,Param.Key)),"Sketch case driver differs from its program");
    }
}
