// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    static object SketchFaceOwner(ISketch Sketch)
    {
        try {
            int Type=0;
            var Reference=Sketch.GetReferenceEntity(ref Type);
            if(Type!=2) return Row("status","not_face","support_type",Type);
            var Face=Reference as IFace2;
            if(Face==null) return Row("status","held","reason","missing face interface","support_type",Type);
            var Owner=Face.GetFeature() as IFeature;
            if(Owner==null || String.IsNullOrEmpty(Owner.Name) || String.IsNullOrEmpty(Owner.GetTypeName2()))
                return Row("status","held","reason","missing face owner","support_type",Type);
            return Row("status","measured","support_type",Type,"feature_name",Owner.Name,"feature_type",Owner.GetTypeName2());
        } catch(Exception) {
            return Row("status","held","reason","face owner query failed");
        }
    }
}
