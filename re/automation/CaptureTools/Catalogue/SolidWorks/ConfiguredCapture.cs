// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    Dictionary<string, object> configuredCase;
    Dictionary<string, object> configuredParams;
    Dictionary<string, object> configuredOptions;

    double ConfiguredValue(string recipe, string parameter, double fallback)
    {
        if (configuredCase == null || (string)configuredCase["recipe"] != recipe
            || !configuredParams.ContainsKey(parameter)) return fallback;
        double value=Convert.ToDouble(configuredParams[parameter]);
        return parameter == "angle_deg" ? value*Math.PI/180 : value*.001;
    }

    static Dictionary<string, object> Configuration(string path)
    {
        var value=Json.Deserialize<Dictionary<string, object>>(File.ReadAllText(path));
        Check(value != null, "Invalid configured authoring fields");
        if (value.ContainsKey("document_kind")) { CheckDocumentConfiguration(value); return value; }
        Check(value.Count == 3 && value.ContainsKey("recipe")
            && value.ContainsKey("parameters") && value.ContainsKey("options"), "Invalid configured authoring fields");
        var parameters=value["parameters"] as Dictionary<string, object>;
        var options=value["options"] as Dictionary<string, object>;
        if(parameters==null) throw new ArgumentException("Configured parameters must be an object");
        object programValue;
        if(options!=null && options.TryGetValue("program",out programValue)) {
            string written=value["recipe"] as string;
            if(IsFeatureInsertProgram(MapValue(programValue))) { CheckFeatureInsertCase(value); return value; }
            if(IsReferenceProgram(MapValue(programValue))) { CheckReferenceCase(value); return value; }
            if(IsSheetFoldProgram(MapValue(programValue))) { CheckSheetFoldCase(value); return value; }
            if(IsSheetFlatPatternProgram(MapValue(programValue))) { CheckSheetFlatPatternCase(value); return value; }
            if(IsSheetEdgeFlangeProgram(MapValue(programValue))) { CheckSheetEdgeFlangeCase(value); return value; }
            if(IsCircularLoftProgram(MapValue(programValue))) { CheckCircularLoftCase(value); return value; }
            if(IsSquarePatchProgram(MapValue(programValue))) { CheckSquarePatchCase(value); return value; }
            if(IsLoftPairProgram(MapValue(programValue))) { CheckLoftPairCase(value); return value; }
            if(IsCurveProgram(MapValue(programValue))) { CheckCurveCase(value); return value; }
            if(IsGuidedPatternProgram(MapValue(programValue))) { CheckGuidedPatternCase(value); return value; }
            if(IsSketchBlockProgram(MapValue(programValue))) { CheckSketchBlockCase(value); return value; }
            if(IsCutSweepProgram(MapValue(programValue))) { CheckCutSweepCase(value); return value; }
            if(IsThinSweepProgram(MapValue(programValue))) { CheckThinSweepCase(value); return value; }
            if(IsSurfaceSweepProgram(MapValue(programValue))) { CheckSurfaceSweepCase(value); return value; }
            if(IsBossSweepProgram(MapValue(programValue))) { CheckBossSweepCase(value); return value; }
            if(IsRevolveSurfaceProgram(MapValue(programValue))) { CheckRevolveSurfaceCase(value); return value; }
            if(IsExtrudeSurfaceProgram(MapValue(programValue))) { CheckExtrudeSurfaceCase(value); return value; }
            if(IsThickenSurfaceProgram(MapValue(programValue))) { CheckThickenSurfaceCase(value); return value; }
            if(IsExtendSurfaceProgram(MapValue(programValue))) { CheckExtendSurfaceCase(value); return value; }
            if(IsOffsetSurfaceProgram(MapValue(programValue))) { CheckOffsetSurfaceCase(value); return value; }
            if(IsPlanarSurfaceProgram(MapValue(programValue))) { CheckPlanarSurfaceCase(value); return value; }
            if(IsConvertFaceEdgesProgram(MapValue(programValue))) { CheckConvertFaceEdgesCase(value); return value; }
            if(IsMassReferenceProgram(MapValue(programValue))) { CheckMassReferenceCase(value); return value; }
            if(IsFaceSketchProgram(MapValue(programValue))) { CheckFaceSketchCase(value); return value; }
            if(IsSheetJogProgram(MapValue(programValue))) { CheckSheetJogCase(value); return value; }
            if(IsSheetSketchedBendProgram(MapValue(programValue))) { CheckSheetSketchedBendCase(value); return value; }
            if(IsSheetBreakCornerProgram(MapValue(programValue))) { CheckSheetBreakCornerCase(value); return value; }
            if(IsSheetCrossBreakProgram(MapValue(programValue))) { CheckSheetCrossBreakCase(value); return value; }
            if(IsSheetConvertProgram(MapValue(programValue))) { CheckSheetConvertCase(value); return value; }
            if(IsSheetTabProgram(MapValue(programValue))) { CheckSheetTabCase(value); return value; }
            if(IsSheetParametersProgram(MapValue(programValue))) { CheckSheetParametersCase(value); return value; }
            if(IsSheetBaseProgram(MapValue(programValue))) { CheckSheetBaseCase(value); return value; }
            if(IsFaceDeleteProgram(MapValue(programValue))) { CheckFaceDeleteCase(value); return value; }
            if(IsFaceEditProgram(MapValue(programValue))) { CheckFaceEditCase(value); return value; }
            if(IsFeaturePatternProgram(MapValue(programValue))) { CheckFeaturePatternCase(value); return value; }
            if(IsFixedFilletProgram(MapValue(programValue))) { CheckFixedFilletCase(value); return value; }
            if(IsFixedChamferProgram(MapValue(programValue))) { CheckFixedChamferCase(value); return value; }
            if(IsBodyOpsProgram(MapValue(programValue))) { CheckBodyOpsCase(value); return value; }
            if(IsCombineProgram(MapValue(programValue))) { CheckCombineCase(value); return value; }
            if(IsRelationProgram(MapValue(programValue))) { CheckRelationCase(value); return value; }
            if(IsSketchProgram(MapValue(programValue))) {
                CheckSketchCase(value);
                return value;
            }
            Check(new[]{"extrude-two-direction","extrude-midplane","extrude-offset-start","extrude-thin","extrude-up-to",
                "revolve-two-direction","revolve-midplane","revolve-thin","revolve-cut","move-body","scale-body","fillet-constant","chamfer-angle-distance","hole-simple","shell","draft-neutral","mirror-body","hole-depth-qualification","hole-support-qualification"}.Contains(written),"Unsupported written native recipe");
            string HoleControl=written=="hole-depth-qualification"?"hole_depth_mm":written=="hole-support-qualification"?"seed_height_mm":null;
            Check(options.Count==(HoleControl==null?4:5) && options.ContainsKey("basis") && options.ContainsKey("direction")
                && options.ContainsKey("variant") && (HoleControl==null || options.ContainsKey(HoleControl)),"Invalid written native case options");
            Check(new[]{"XY","YZ","XZ"}.Contains(options["basis"] as string),"Invalid written native basis");
            Check(options["direction"] is int && ((int)options["direction"]==1 || (int)options["direction"]==-1),"Invalid written native direction");
            CheckProgram(MapValue(programValue));
            if(written=="fillet-constant") {
                Check((string)options["basis"]=="XY" && (int)options["direction"]==1,"Fillet seed requires XY positive orientation");
                Check(new[]{"baseline","units-inch","tangent-chain-off"}.Contains(options["variant"] as string),"Unsupported fillet variation");
                Check(parameters.Count==1 && parameters.ContainsKey("radius_mm"),"Unsupported fillet parameter roster");
                Check(NumberValue(parameters,"radius_mm").Equals(NumberValue(MapValue(MapValue(programValue)["operation"]),"radius_mm")),"Fillet parameter binding differs");
            }
            if(written=="scale-body") {
                var ScaleOperation=MapValue(MapValue(options["program"])["operation"]);
                Check(TextValue(ScaleOperation,"kind")=="scale_body","Scale operation differs from its written recipe");
                Check((string)options["basis"]=="XY" && (int)options["direction"]==1,"Scale seed requires XY positive orientation");
                Check(new[]{"baseline","units-inch"}.Contains(options["variant"] as string),"Unsupported scale variation");
                Check(parameters.Count==1 && parameters.ContainsKey("factor"),"Unsupported scale parameter roster");
                Check(NumberValue(parameters,"factor").Equals(NumberValue(ScaleOperation,"factor")),"Scale parameter binding differs");
            }
            if(written=="move-body") {
                var MoveOperation=MapValue(MapValue(options["program"])["operation"]);
                Check(TextValue(MoveOperation,"kind")=="move_body","Move operation differs from its written recipe");
                Check((string)options["basis"]=="XY" && (int)options["direction"]==1,"Move seed requires XY positive orientation");
                Check(new[]{"baseline","units-inch"}.Contains(options["variant"] as string),"Unsupported move variation");
                Check(parameters.Count==1 && parameters.ContainsKey("dx_mm"),"Unsupported move parameter roster");
                Check(NumberValue(parameters,"dx_mm").Equals(NumberValue(MoveOperation,"dx_mm")),"Move parameter binding differs");
            }
            if(written=="shell") {
                var ShellOperation=MapValue(MapValue(options["program"])["operation"]);
                Check(TextValue(ShellOperation,"kind")=="shell","Shell operation differs from its written recipe");
                Check((string)options["basis"]=="XY" && (int)options["direction"]==1,"Shell seed requires XY positive orientation");
                Check(new[]{"baseline","units-inch"}.Contains(options["variant"] as string),"Unsupported shell variation");
                Check(parameters.Count==1 && parameters.ContainsKey("thickness_mm"),"Unsupported shell parameter roster");
                Check(NumberValue(parameters,"thickness_mm").Equals(NumberValue(ShellOperation,"thickness_mm")),"Shell parameter binding differs");
            }
            if(written=="mirror-body") {
                var MirrorSeed=MapValue(MapValue(options["program"])["seed"]);
                Check((string)options["basis"]=="XY" && (int)options["direction"]==1 && new[]{"baseline","units-inch"}.Contains(options["variant"] as string),"Unsupported mirror seed orientation or variation");
                Check(parameters.Count==1 && parameters.ContainsKey("seed_width_mm") && NumberValue(parameters,"seed_width_mm").Equals(NumberValue(MirrorSeed,"width_mm")),"Mirror seed driving width differs");
            }
            if(written=="draft-neutral") {
                var DraftOperation=MapValue(MapValue(options["program"])["operation"]);
                Check(TextValue(DraftOperation,"kind")=="draft_neutral","Neutral draft operation differs from its written recipe");
                Check((string)options["basis"]=="XY" && (int)options["direction"]==1,"Draft seed requires XY positive orientation");
                Check(new[]{"baseline","units-inch"}.Contains(options["variant"] as string),"Unsupported neutral draft variation");
                Check(parameters.Count==1 && parameters.ContainsKey("angle_deg") && NumberValue(parameters,"angle_deg").Equals(NumberValue(DraftOperation,"angle_deg")),"Draft parameter roster or binding differs");
            }
            if(written=="hole-simple" || HoleControl!=null) {
                var HoleOperation=MapValue(MapValue(options["program"])["operation"]);
                Check(TextValue(HoleOperation,"kind")=="simple_hole","Simple hole operation differs from its written recipe");
                Check((string)options["basis"]=="XY" && (int)options["direction"]==1,"Hole seed requires XY positive orientation");
                Check(new[]{"baseline","units-inch","through-all"}.Contains(options["variant"] as string),"Unsupported simple hole variation");
                Check(parameters.Count==1 && parameters.ContainsKey("diameter_mm"),"Unsupported hole parameter roster");
                Check(NumberValue(parameters,"diameter_mm").Equals(NumberValue(HoleOperation,"diameter_mm")),"Hole parameter binding differs");
                Check((TextValue(MapValue(HoleOperation["end"]),"kind")=="through_all")==((string)options["variant"]=="through-all"),"Hole end differs from its selected variation");
                if(HoleControl=="hole_depth_mm") Check((string)options["variant"]=="baseline" && TextValue(MapValue(HoleOperation["end"]),"kind")=="blind"
                    && NumberValue(options,HoleControl).Equals(NumberValue(MapValue(HoleOperation["end"]),"depth1_mm")),"Hole depth control differs from its blind end");
                if(HoleControl=="seed_height_mm") Check(NumberValue(options,HoleControl).Equals(NumberValue(MapValue(MapValue(options["program"])["seed"]),"height_mm")),"Hole support control differs from its seed");
            }
            if(written=="chamfer-angle-distance") {
                Check(TextValue(MapValue(MapValue(programValue)["operation"]),"kind")=="chamfer","Chamfer operation differs from its written recipe");
                Check((string)options["basis"]=="XY" && (int)options["direction"]==1,"Chamfer seed requires XY positive orientation");
                Check(new[]{"baseline","units-inch"}.Contains(options["variant"] as string),"Unsupported chamfer variation");
                Check(parameters.Count==1 && parameters.ContainsKey("distance_mm"),"Unsupported chamfer parameter roster");
                Check(NumberValue(parameters,"distance_mm").Equals(NumberValue(MapValue(MapValue(programValue)["operation"]),"distance_mm")),"Chamfer parameter binding differs");
            }
            return value;
        }
        var names=new Dictionary<string, string[]> {
            {"P01",new[]{"width_mm","height_mm"}}, {"P02",new[]{"diameter_mm"}},
            {"P03",new[]{"width_mm","height_mm","depth_mm"}},
            {"P04",new[]{"width_mm","height_mm","depth_mm","cut_width_mm","cut_height_mm","cut_depth_mm"}},
            {"P05",new[]{"inner_radius_mm","outer_radius_mm","height_mm","angle_deg"}}
        };
        string recipe=value["recipe"] as string;
        string[] parameterNames;
        Check(recipe != null && names.TryGetValue(recipe,out parameterNames)
            && parameters.Keys.OrderBy(name=>name).SequenceEqual(parameterNames.OrderBy(name=>name)),
            "Configured parameters differ from the reviewed recipe");
        foreach(var parameter in parameters.Values)
        {
            Check(parameter is int || parameter is long || parameter is double || parameter is decimal,
                "Driving parameters must be numbers");
            double number=Convert.ToDouble(parameter);
            Check(!double.IsNaN(number) && !double.IsInfinity(number) && number>0,
                "Driving parameters must be finite and positive");
        }
        Check(options != null && (options.Count==3 || (options.Count==4 && recipe=="P03" && options.ContainsKey("native_depth_name") && options["native_depth_name"] is bool && (bool)options["native_depth_name"])) && options.ContainsKey("basis")
            && options.ContainsKey("direction") && options.ContainsKey("termination"), "Invalid configured options");
        string basis=options["basis"] as string, termination=options["termination"] as string;
        Check(basis=="XY" || basis=="YZ" || basis=="XZ", "Unsupported configured support basis");
        Check(options["direction"] is int && ((int)options["direction"]==1 || (int)options["direction"]==-1),
            "Configured direction must be integer one or minus one");
        Check(termination=="blind" || termination=="through_all", "Unsupported configured termination");
        Check(recipe=="P03" || (int)options["direction"]==1, "Reverse direction requires P03");
        Check(recipe=="P04" || termination=="blind", "Through all requires P04");
        if(recipe=="P04") Check(Convert.ToDouble(parameters["cut_width_mm"])<Convert.ToDouble(parameters["width_mm"])
            && Convert.ToDouble(parameters["cut_height_mm"])<Convert.ToDouble(parameters["height_mm"])
            && Convert.ToDouble(parameters["cut_depth_mm"])<Convert.ToDouble(parameters["depth_mm"]),
            "Configured cut must remain strictly inside its parent dimensions");
        if(recipe=="P05") Check(basis=="XZ" && Convert.ToDouble(parameters["angle_deg"])<=360
            && Convert.ToDouble(parameters["inner_radius_mm"])<Convert.ToDouble(parameters["outer_radius_mm"]),
            "Configured revolution requires XZ support ordered radii and bounded angle");
        return value;
    }

    public static void CheckConfigured(string path) { CheckPrerequisites(path); Configuration(path); }

    Dictionary<string, object> ConfiguredRecipe(string recipe)
    {
        var original=recipes.Single(row=>(string)row["id"]==recipe);
        var result=Json.Deserialize<Dictionary<string, object>>(Json.Serialize(original));
        result["driving_parameters"]=configuredParams;
        var edits=new List<object>();
        foreach(var parameter in configuredParams)
        {
            if(recipe=="P04" && parameter.Key=="cut_depth_mm"
                && (string)configuredOptions["termination"]=="through_all") continue;
            double current=Convert.ToDouble(parameter.Value), changed=current*1.1;
            if(parameter.Key=="angle_deg") changed=current/2;
            if(parameter.Key=="inner_radius_mm") changed=(current+Convert.ToDouble(configuredParams["outer_radius_mm"]))/2;
            if(parameter.Key.StartsWith("cut_")) {
                string parent=parameter.Key.Substring(4);
                changed=(current+Convert.ToDouble(configuredParams[parent]))/2;
            }
            edits.Add(Row("parameter",parameter.Key,"value",changed));
        }
        result["independent_edits"]=edits;
        return result;
    }

    public static void RunConfigured(object application, string repo, string output, string configuration, string phase)
    {
        if(phase=="sketch-identity") {
            RunSketchIdentity(application,repo,output,configuration);
            return;
        }
        if(phase=="annular-restore" || phase=="annular-reopen") {
            RunAnnularConfigured(application as ISldWorks,repo,output,configuration,phase);
            return;
        }
        Check(phase=="first" || phase=="second", "Configured authoring requires first or second phase");
        CheckPrerequisites(configuration);
        var configured=Configuration(configuration);
        bool document=configured.ContainsKey("document_kind");
        if(document) Check(!DesktopRetain && !RoutineReadback, "Document fixtures require fresh owned processes");
        var owned=application as ISldWorks;
        Check(owned!=null && (DesktopRetain ? owned.GetDocumentCount()==DesktopRetained.Count : owned.GetDocumentCount()==0), "Configured authoring requires an empty owned application");
        var run=new SolidWorksCapture(owned,repo,output);
        run.StageProcessId=owned.GetProcessID();
        run.configuredCase=configured;
        run.documentConfigurationPath=configuration;
        run.configuredParams=(Dictionary<string,object>)configured["parameters"];
        run.configuredOptions=(Dictionary<string,object>)configured["options"];
        string recipe=(string)configured["recipe"], pin=Hash(configuration);
        string directory=Path.Combine(output,recipe), firstPath=Path.Combine(directory,"first.json");
        if(phase=="first") Check(!Directory.Exists(directory), "Select a fresh configured recipe directory");
        else {
            var first=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(firstPath));
            Check(first.ContainsKey("configuration_sha256") && (string)first["configuration_sha256"]==pin,
                "Configured authoring changed between native phases");
        }
        bool preference=owned.GetUserPreferenceToggle(10);
        owned.SetUserPreferenceToggle(10,false);
        bool completed=false;
        Exception failure=null;
        run.MarkStage("preparation");
        try {
            var specification=(document || run.IsProgram())?null:run.ConfiguredRecipe(recipe);
            if(phase=="first") {
                if(document) run.DocumentFirst(); else if(run.IsProgram()) run.ProgramFirst(); else run.First(specification);
                var first=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(firstPath));
                first["configuration_sha256"]=pin;
                first["configured_case"]=configured;
                Write(firstPath,first);
            } else {
                if(document) run.DocumentSecond(); else if(run.IsProgram()) run.ProgramSecond(); else run.Second(specification);
                string measurements=Path.Combine(directory,"measurements.json"), receipt=Path.Combine(directory,"receipt.json");
                var report=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(measurements));
                report["configuration_sha256"]=pin;
                report["configured_case"]=configured;
                if(RoutineReadback) {
                    report["verification_mode"]="document_reopen";
                    var observed=(Dictionary<string,object>)report["observations"];
                    observed["document_reopen"]=observed["fresh_reopen"];
                    observed.Remove("fresh_reopen");
                }
                report["authoring_origin"]=document?"Independently authored through typed native document operations":run.IsProgram()?"Independently authored through typed native operations from the source pinned written recipe"
                    :"Independently authored through the SOLIDWORKS API from the configured paired recipe";
                Write(measurements,report);
                var received=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(receipt));
                received["measurement_receipt_sha256"]=Hash(measurements);
                received["configuration_sha256"]=pin;
                Write(receipt,received);
            }
            Check(Hash(configuration)==pin, "Configured authoring input changed during execution");
            CheckPrerequisites(configuration);
            completed=true;
        } catch(Exception error) {
            failure=error;
            throw;
        } finally {
            run.FinishConfiguredStages(phase,completed,failure,()=>owned.SetUserPreferenceToggle(10,preference));
        }
    }
}
