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
    static Dictionary<string,object> DrawingSheetProgram(Dictionary<string,object> program)
    {
        Check(TextValue(program,"document_kind")=="drawing", "Expected drawing program");
        object[] sheets=Array(program["sheets"]);
        Check(sheets.Length==1,"Drawing requires exactly one sheet");
        var sheet=MapValue(sheets[0]);
        Check(Array(sheet["views"]).Length==3,"Drawing requires exactly three views");
        Check(sheet["show_hidden"] is bool,"Invalid drawing visibility");
        Check(new[]{"first_angle","third_angle"}.Contains(TextValue(sheet,"projection")),"Invalid drawing projection");
        return sheet;
    }

    static void SetDrawingSheet(ISheet sheet, Dictionary<string,object> target)
    {
        double[] properties=(double[])sheet.GetProperties2();
        Check(properties.Length>=8,"Missing drawing sheet properties");
        sheet.SetName(TextValue(target,"name"));
        sheet.SetProperties2(12,(int)properties[1],NumberValue(target,"scale"),1.0,
            TextValue(target,"projection")=="first_angle",NumberValue(target,"width_m"),NumberValue(target,"height_m"),properties[7]!=0);
    }

    void BuildDrawingDocument(ModelDoc2 model, Dictionary<string,object> program, string resolvedModelPath)
    {
        Check(Path.IsPathRooted(resolvedModelPath) && File.Exists(resolvedModelPath),"Drawing source is not an existing absolute path");
        var drawing=(IDrawingDoc)model;
        var sheet=DrawingSheetProgram(program);
        Check(Array(drawing.GetSheetNames()).Length==1,"Drawing template must contain one sheet");
        SetDrawingSheet((ISheet)drawing.GetCurrentSheet(),sheet);
        foreach (object value in Array(sheet["views"])) {
            var view=MapValue(value);
            string orientation=TextValue(view,"orientation");
            Check(new[]{"front","top","right"}.Contains(orientation),"Unsupported drawing orientation");
            object[] position=Array(view["position_m"]);
            Check(position.Length==2,"Invalid drawing position");
            IView created=drawing.CreateDrawViewFromModelView3(resolvedModelPath,"*"+char.ToUpperInvariant(orientation[0])+orientation.Substring(1),Convert.ToDouble(position[0]),Convert.ToDouble(position[1]),0);
            Check(created!=null && created.SetName2(TextValue(view,"name")),"Drawing view creation or naming failed");
        }
        ApplyDrawingDocument(model,program);
    }

    void ApplyDrawingDocument(ModelDoc2 model, Dictionary<string,object> program)
    {
        var drawing=(IDrawingDoc)model;
        var target=DrawingSheetProgram(program);
        SetDrawingSheet((ISheet)drawing.GetCurrentSheet(),target);
        var views=new Dictionary<string,IView>();
        IView item=(IView)drawing.GetFirstView();
        Check(item!=null,"Drawing sheet view missing");
        for (item=(IView)item.GetNextView(); item!=null; item=(IView)item.GetNextView()) views.Add(item.GetName2(),item);
        Check(views.Count==3,"Unexpected drawing view count");
        foreach (object value in Array(target["views"])) {
            var desired=MapValue(value);
            string name=TextValue(desired,"name");
            Check(views.ContainsKey(name),"Drawing view missing: "+name);
            IView view=views[name];
            Check(String.Equals(view.GetOrientationName(),"*"+TextValue(desired,"orientation"),StringComparison.OrdinalIgnoreCase),"Drawing view orientation changed");
            object[] position=Array(desired["position_m"]);
            Check(position.Length==2,"Invalid drawing view position");
            view.Position=new double[]{Convert.ToDouble(position[0]),Convert.ToDouble(position[1])};
            Check(view.SetDisplayMode3(false,(bool)target["show_hidden"]?1:2,false,false),"Drawing display mode failed");
        }
        Check(model.ForceRebuild3(false),"Drawing rebuild failed");
    }

    Dictionary<string,object> MeasureDrawingDocument(ModelDoc2 model)
    {
        var drawing=(IDrawingDoc)model;
        object[] sheetNames=Array(drawing.GetSheetNames());
        Check(sheetNames.Length==1 && drawing.ActivateSheet((string)sheetNames[0]),"Expected exactly one readable sheet");
        var sheet=(ISheet)drawing.GetCurrentSheet();
        double[] properties=(double[])sheet.GetProperties2();
        Check(properties.Length>=8 && properties[3]!=0,"Invalid sheet properties");
        IView item=(IView)drawing.GetFirstView();
        Check(item!=null,"Missing sheet view");
        var views=new Dictionary<string,object>();
        int? display=null;
        for (item=(IView)item.GetNextView();item!=null;item=(IView)item.GetNextView()) {
            string name=item.GetName2(), orientation=item.GetOrientationName();
            int mode=item.GetDisplayMode2();
            Check((mode==1 || mode==2) && (!display.HasValue || display.Value==mode),"Inconsistent view display modes");
            display=mode;
            string source=item.GetReferencedModelName();
            Check(Path.IsPathRooted(source) && File.Exists(source),"Drawing view reference is not an existing absolute file");
            double[] position=(double[])item.Position;
            Check(position.Length==2 && !String.IsNullOrEmpty(orientation) && orientation[0]=='*',"Invalid drawing view data");
            views.Add(name,Row("name",name,"orientation",orientation.Substring(1).ToLowerInvariant(),"position_m",position,"sha256",Hash(source)));
        }
        Check(views.Count==3 && views.ContainsKey("Front") && views.ContainsKey("Top") && views.ContainsKey("Right"),"Unexpected drawing view roster");
        return Row("document_kind","drawing","sheets",new object[]{Row("name",sheet.GetName(),"width_m",properties[5],"height_m",properties[6],"scale",properties[2]/properties[3],"projection",properties[4]!=0?"first_angle":"third_angle","show_hidden",display.Value==1,"views",new object[]{views["Front"],views["Top"],views["Right"]})});
    }
    static void CheckDrawingSources(IModelDoc2 Document, string Expected, List<object> Views, List<object> Instances)
    {
        var SheetView=((IDrawingDoc)Document).GetFirstView() as IView;
        Check(SheetView!=null,"Missing drawing sheet");
        var Names=new HashSet<string>(StringComparer.Ordinal);
        for(var View=SheetView.GetNextView() as IView; View!=null; View=View.GetNextView() as IView) {
            Check(Names.Add(View.GetName2()),"Duplicate drawing view");
            string Source=View.GetReferencedModelName();
            Check(Path.IsPathRooted(Source) && String.Equals(Path.GetFullPath(Source),Expected,StringComparison.OrdinalIgnoreCase),
                "Drawing view has a different model dependency");
            if(Views!=null) {
                var Root=View.RootDrawingComponent;
                var Instance=Root==null?null:Root.Component;
                Check(Instance!=null,"Missing instance for drawing model replacement");
                Views.Add(View);
                Instances.Add(Instance);
            }
        }
        Check(Names.SetEquals(new[]{"Front","Top","Right"}),"Drawing model replacement needs exactly three named views");
    }

    void ReplaceDrawingSource(IModelDoc2 Document, string Previous, string Target)
    {
        CheckPrerequisites(documentConfigurationPath);
        Check(!String.Equals(Previous,Target,StringComparison.OrdinalIgnoreCase),"Drawing edit did not change model");
        var Views=new List<object>();
        var Instances=new List<object>();
        CheckDrawingSources(Document,Previous,Views,Instances);
        Check(((IDrawingDoc)Document).ReplaceViewModel(Target,Views.ToArray(),Instances.ToArray()),
            "Drawing model replacement failed");
        Rebuild(Document);
        CheckDrawingSources(Document,Target,null,null);
        CheckPrerequisites(documentConfigurationPath);
    }
}
