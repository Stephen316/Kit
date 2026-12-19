// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    static bool DesktopRetain;
    static bool DesktopAuthorPhase;
    static string DesktopSaveCampaign;
    static string DesktopReopenDirectory;
    static readonly HashSet<string> DesktopRetained=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    static readonly List<Dictionary<string,object>> DesktopReopenCopies=new List<Dictionary<string,object>>();

    public static object RunRetainedBatch(object native,string repository,string output,string manifest,string phase,string campaign,string session)
    {
        var application=native as ISldWorks;
        Check(application!=null,"Retained batch requires the owned SOLIDWORKS interface");
        Check(!DesktopRetain && application.GetDocumentCount()==0,"Retained batch requires a fresh empty owned process");
        Check(campaign.Length==48 && campaign.All(value=>"0123456789abcdef".IndexOf(value)>=0),"Invalid desktop save campaign");
        DesktopSaveCampaign=campaign;
        DesktopRetain=true;
        DesktopAuthorPhase=phase=="first";
        DesktopReopenDirectory=DesktopAuthorPhase?null:Path.GetFullPath(session);
        DesktopRetained.Clear();
        DesktopReopenCopies.Clear();
        application.UserControlBackground=true;
        Check(application.UserControlBackground,"Retained batch requires owned background lifetime");
        application.Visible=false;
        try {
            var control=new SolidWorksCapture(application,repository,output);
            var before=control.Control("desktop group before");
            LastStep="";
            try { RunBatch(application,repository,output,manifest,phase); }
            catch(System.Runtime.InteropServices.COMException) { Console.WriteLine("Native fault after step: "+LastStep); throw; }
            var after=control.Control("desktop group after");
            int count=application.GetDocumentCount();
            Check(count==DesktopRetained.Count && count>0,"Retained document roster differs from native count");
            var result=Row("pid",application.GetProcessID(),"phase",phase,"initial_documents",0,
                "background_control",true,"normal_exit_requested",false,"cleanup_errors",new string[0],
                "documents_at_stop",count,"retained_documents",DesktopRetained.OrderBy(path=>path).Select(path=>Row("path",path,"sha256",Hash(path))).ToArray(),
                "exit_method","owned_force_stop","healthy_control_before",before,"healthy_control_after",after);
            if(!DesktopAuthorPhase) result["reopen_copies"]=DesktopReopenCopies.ToArray();
            return result;
        } finally {
            DesktopRetain=false;
            DesktopAuthorPhase=false;
            DesktopSaveCampaign=null;
            DesktopReopenDirectory=null;
            DesktopReopenCopies.Clear();
        }
    }
}
