// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    Dictionary<string,object> IdentityOwner(IModelDoc2 Document,Func<ISketch> ReadSketch,string Source)
    {
        var Result=Row("sketch_reference",Row("status","api_unavailable"));
        string Stage="get_sketch";
        try {
            var Sketch=ReadSketch();
            if(Sketch==null) {
                Result["owner_scope"]=Row("status","missing_sketch","source",Source);
                return Result;
            }
            Result["sketch_reference"]=IdentityRef(Document,Sketch);
            Stage="query_feature";
            var Feature=NativeAs<IFeature>(Sketch);
            if(Feature==null) {
                Result["owner_scope"]=Row("status","feature_interface_unavailable","source",Source);
                return Result;
            }
            Stage="feature_metadata";
            string Name=Feature.Name,Kind=Feature.GetTypeName2();
            Result["owner_scope"]=String.IsNullOrEmpty(Name)||String.IsNullOrEmpty(Kind)
                ? Row("status","feature_metadata_unavailable","source",Source)
                : Row("status","observed","source",Source,"feature_name",Name,"feature_type",Kind);
        } catch(Exception Error) {
            Result["owner_scope"]=Row("status","api_error","source",Source,"stage",Stage,
                "error_class",Error.GetType().Name,"hresult",Marshal.GetHRForException(Error));
        }
        return Result;
    }
}
