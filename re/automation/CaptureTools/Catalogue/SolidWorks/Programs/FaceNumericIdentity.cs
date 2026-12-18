// SPDX-License-Identifier: MIT
using System;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    static object FaceNumericIdentity(IFace2 Face)
    {
        try {
            return Row("status","observed","face_id",Face.GetFaceId(),"feature_id",Face.GetFeatureId());
        } catch(Exception) {
            return Row("status","unavailable");
        }
    }
}
