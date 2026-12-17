// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    object RevolveAxisIdentity(IModelDoc2 Document,IRevolveFeatureData2 Definition)
    {
        bool Accessed=false, ReleaseFailed=false;
        object Result;
        try {
            Accessed=Definition.AccessSelections(Document,null);
            Result=Accessed ? RevolveAxisSelection(Document,Definition)
                : Row("status","held","reason","selection access unavailable");
        } catch(Exception) {
            Result=Row("status","held","reason","axis identity query failed");
        } finally {
            if(Accessed) {
                try { Definition.ReleaseSelectionAccess(); }
                catch(Exception) { ReleaseFailed=true; }
            }
        }
        return ReleaseFailed ? Row("status","held","reason","selection release failed") : Result;
    }

    object RevolveAxisSelection(IModelDoc2 Document,IRevolveFeatureData2 Definition)
    {
        var Axis=Definition.Axis as ISketchSegment;
        if(Axis==null || !Axis.ConstructionGeometry || Axis.GetType()!=0)
            return Row("status","held","reason","axis is not a construction line");
        var Matches=new List<IFeature>();
        foreach(var Feature in Features(Document)) {
            if(Feature.GetTypeName2()!="ProfileFeature") continue;
            var Sketch=Feature.GetSpecificFeature2() as ISketch;
            if(Sketch==null) continue;
            foreach(var Item in Array(Sketch.GetSketchSegments())) {
                var Segment=Item as ISketchSegment;
                if(Segment!=null && app.IsSame(Axis,Segment)==1) Matches.Add(Feature);
            }
        }
        if(Matches.Count!=1 || String.IsNullOrEmpty(Matches[0].Name))
            return Row("status","held","reason","axis sketch identity is ambiguous");
        return Row("status","measured","sketch_name",Matches[0].Name,"segment_id",Axis.GetID(),
                   "segment_type",Axis.GetType(),"construction",Axis.ConstructionGeometry,
                   "selection_type",Definition.GetAxisType());
    }
}
