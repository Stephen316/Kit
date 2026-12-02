// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed partial class P04Readback
{
    static object PresentationValue(Func<object> read)
    {
        try
        {
            var value = read();
            return value == null || String.Empty.Equals(value)
                ? Row("status", "unresolved", "reason", "empty")
                : Row("status", "observed", "value", value);
        }
        catch (COMException error)
        {
            return Row("status", "unresolved", "reason", "com_error", "hresult", error.ErrorCode);
        }
        catch (NotImplementedException)
        {
            return Row("status", "unresolved", "reason", "not_implemented");
        }
    }

    public static void RunBossPresentationPhase(string planPath, string documentPath, string controlPath,
        string executable, string launchPath, string rawPath)
    {
        var observations = new List<object>();
        RunBossPhase(planPath, documentPath, controlPath, executable, launchPath, rawPath,
            (model, profile, stage) => observations.Add(Row("stage", stage, "profile", profile.Name,
                "document_title", PresentationValue(() => model.GetTitle()),
                "document_display_sketches", PresentationValue(() => model.Extension.GetUserPreferenceToggle(
                    (int)swUserPreferenceToggle_e.swDisplaySketches,
                    (int)swUserPreferenceOption_e.swDetailingNoOptionSpecified)),
                "sketch_feature_visible_code", PresentationValue(() => profile.Visible))));
        var launch = WitnessObject(Json.DeserializeObject(File.ReadAllText(launchPath)));
        var raw = WitnessObject(Json.DeserializeObject(File.ReadAllText(rawPath)));
        string rawDirectory = Path.GetDirectoryName(Path.GetFullPath(rawPath));
        string presentationPath = Path.GetFullPath(rawDirectory + Path.DirectorySeparatorChar + "Presentation.json");
        PublishTicket(presentationPath,
            Row("schema", 1, "phase", launch["phase"], "plan_sha256", launch["plan_sha256"],
                "launch_sha256", raw["launch_sha256"], "raw_sha256", WitnessDigest(rawPath),
                "input_sha256", raw["input_sha256"], "output_sha256", raw["output_sha256"],
                "observations", observations));
    }
}
