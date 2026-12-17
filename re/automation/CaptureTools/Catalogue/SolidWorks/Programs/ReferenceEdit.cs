// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    void ReferenceProgramEdit(IModelDoc2 Document,Dictionary<string,object> Program,string Parameter,double Value)
    {
        var Binding=MapValue(MapValue(Program["bindings"])[Parameter]);
        Check(TextValue(Binding,"owner")=="RecipeFeature" && (Parameter=="offset_mm" || Parameter=="angle_deg"),"Unbound reference edit owner");
        Check(!double.IsNaN(Value) && !double.IsInfinity(Value) && Value>=(Parameter=="offset_mm"?.0001:.01) && Value<=(Parameter=="offset_mm"?1000:179.99),"Reference edit outside bounded domain");
        var Owner=Features(Document).Single(Found=>Found.Name=="RecipeFeature");
        var Driver=Dimensions(Owner).Single(Found=>Found.Name==Parameter);
        double Requested=Value*(Parameter=="angle_deg"?Math.PI/180:.001);
        Check(Driver.DrivenState==2 && Driver.SetSystemValue3(Requested,1,null)==0,"Set owned reference driving dimension");
        Rebuild(Document);
        Check(Math.Abs(Driver.SystemValue-Requested)<1e-10,"Reference edit readback differs");
    }
}
