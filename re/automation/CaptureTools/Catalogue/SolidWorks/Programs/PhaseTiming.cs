// SPDX-License-Identifier: MIT
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;

public sealed partial class SolidWorksCapture
{
    readonly List<object> StageTimings=new List<object>();
    readonly Stopwatch StageClock=new Stopwatch();
    string StageName;
    int StageProcessId;

    void MarkStage(string name)
    {
        if(StageProcessId==0) StageProcessId=app.GetProcessID();
        if(StageName!=null) StageTimings.Add(Row("stage",StageName,"seconds",StageClock.Elapsed.TotalSeconds));
        StageName=name;
        StageClock.Restart();
    }

    void FinishStages(string phase, bool completed, Exception failure=null)
    {
        string failedStage=completed?null:StageName;
        MarkStage(null);
        var Receipt=Row("phase",phase,"completed",completed,
            "pid",StageProcessId,"stages",StageTimings,"failed_stage",failedStage,
            "failure",failure==null?null:(failure.TargetSite!=null&&failure.TargetSite.Name=="Check"?"":"after step "+LastStep+": ")+failure.ToString(),
            "document_cleanup_failures",failure==null?null:failure.Data["document_cleanup_failures"],
            "revolution_probe",failure==null?null:failure.Data["revolution_probe"]);
        if(failure!=null && failure.Data.Contains("curve_geometry_failure"))
            Receipt["curve_geometry_failure"]=failure.Data["curve_geometry_failure"];
        Write(Path.Combine(output,phase+"-timings.json"),Receipt);
    }

    void FinishConfiguredStages(string phase,bool completed,Exception failure,Action restore)
    {
        try {
            try { FinishStages(phase,completed,failure); }
            catch(Exception diagnostic) {
                if(failure==null) { failure=diagnostic; throw; }
                failure.Data["timing_failure"]=diagnostic.ToString();
                Console.Error.WriteLine("Timing receipt failure: "+diagnostic);
            }
        } finally {
            try { restore(); }
            catch(Exception cleanup) {
                if(failure==null) throw;
                failure.Data["preference_restore_failure"]=cleanup.ToString();
                Console.Error.WriteLine("Preference restoration failure: "+cleanup);
            }
        }
    }
}
