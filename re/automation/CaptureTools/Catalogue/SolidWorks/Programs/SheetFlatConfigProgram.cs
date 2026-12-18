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
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    Dictionary<string,object> SheetFlatConfigMeasure(IModelDoc2 Document,string Label)
    {
        Check(Document.IGetActiveConfiguration().Name=="FlatDerived","Flat configuration must be active");
        var Reading=SheetFlatPatternMeasure(Document,Label);
        var Names=Array(Document.GetConfigurationNames()).Cast<string>().OrderBy(Name=>Name).ToArray();
        var Parent=Document.GetConfigurationByName("BentBase") as IConfiguration;
        var Derived=Document.GetConfigurationByName("FlatDerived") as IConfiguration;
        Check(Parent!=null && Derived!=null && !Parent.IsDerived() && Derived.IsDerived() && Derived.GetParent()!=null,"Read configuration ancestry");
        string ParentName=Derived.GetParent().Name;
        bool FlatSuppressed=Features(Document).Single(Feature=>Feature.Name=="FlatPatternFeature").IsSuppressed();
        Dictionary<string,object> Bent=null; bool BentSuppressed=false;
        try {
            Check(Document.ShowConfiguration2("BentBase"),"Activate bent parent configuration"); Rebuild(Document);
            BentSuppressed=Features(Document).Single(Feature=>Feature.Name=="FlatPatternFeature").IsSuppressed();
            Bent=SheetEdgeFlangeMeasure(Document,"bent parent");
        } finally { Check(Document.ShowConfiguration2("FlatDerived"),"Restore derived flat configuration"); Rebuild(Document); }
        Check(Document.IGetActiveConfiguration().Name=="FlatDerived","Restore active derived configuration");
        Reading["configurations"]=Row("names",Names,"parent_name",Parent.Name,"parent_is_derived",Parent.IsDerived(),
            "derived_name",Derived.Name,"derived_is_derived",Derived.IsDerived(),"derived_parent",ParentName,
            "flat_suppressed",FlatSuppressed,"bent_suppressed",BentSuppressed,"bent",Bent);
        return Reading;
    }
}
