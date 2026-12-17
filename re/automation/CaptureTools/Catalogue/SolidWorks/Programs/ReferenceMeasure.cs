// SPDX-License-Identifier: MIT
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    Dictionary<string,object> ReferenceProgramRead(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=MeasureReference(Document,TextValue(MapValue(Program["profile"]),"recipe"),Label);
        if(Label=="as built") Reading["authoring_api_calls"]=referenceCalls;
        return Reading;
    }
}
