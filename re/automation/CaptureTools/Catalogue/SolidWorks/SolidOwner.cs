// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.ExceptionServices;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Threading;
using System.Collections.Generic;
using System.Text;
using System.Web.Script.Serialization;
using Microsoft.Win32.SafeHandles;
using SolidWorks.Interop.sldworks;

public static class SolidOwner
{
    const int MissingObject = unchecked((int)0x800401E3);
    const int CallRejected = unchecked((int)0x80010001);

    [DllImport("ole32.dll", ExactSpelling = true)]
    static extern int GetRunningObjectTable(int reserved, out IRunningObjectTable table);

    [DllImport("ole32.dll", CharSet = CharSet.Unicode, ExactSpelling = true)]
    static extern int CreateItemMoniker(string separator, string item, out IMoniker moniker);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    static extern bool QueryFullProcessImageNameW(SafeProcessHandle process, uint flags,
        StringBuilder path, ref int length);

    static object FindOwned(int pid)
    {
        IRunningObjectTable table=null;
        IMoniker moniker=null;
        try {
            Marshal.ThrowExceptionForHR(GetRunningObjectTable(0,out table));
            Marshal.ThrowExceptionForHR(CreateItemMoniker(null,
                "SolidWorks_PID_"+pid.ToString(CultureInfo.InvariantCulture),out moniker));
            object found;
            Marshal.ThrowExceptionForHR(table.GetObject(moniker,out found));
            return found;
        } finally {
            if(moniker!=null) Marshal.ReleaseComObject(moniker);
            if(table!=null) Marshal.ReleaseComObject(table);
        }
    }

    internal static string ReadImage(Process process)
    {
        var image=new StringBuilder(32768);
        int length=image.Capacity;
        if(!QueryFullProcessImageNameW(process.SafeHandle,0,image,ref length))
            throw new Win32Exception(Marshal.GetLastWin32Error(),"Could not read the held SOLIDWORKS process image");
        return Path.GetFullPath(image.ToString());
    }

    internal static void Verify(Process process, string expected, long created, int session)
    {
        if(process.HasExited)
            throw new InvalidOperationException("The held SOLIDWORKS process exited during passive attachment pid="+process.Id+
                " exit_code="+process.ExitCode);
        long observedCreated=process.StartTime.ToUniversalTime().ToFileTimeUtc();
        if(observedCreated!=created)
            throw new InvalidOperationException("The held SOLIDWORKS process creation time changed during passive attachment pid="+process.Id+
                " expected="+created+" observed="+observedCreated);
        int observedSession=process.SessionId;
        if(observedSession!=session)
            throw new InvalidOperationException("The held SOLIDWORKS process session changed during passive attachment pid="+process.Id+
                " expected="+session+" observed="+observedSession);
        string image=ReadImage(process);
        if(!String.Equals(image,Path.GetFullPath(expected),
            StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("The held SOLIDWORKS process image changed during passive attachment pid="+process.Id+
                " expected="+Path.GetFullPath(expected)+" observed="+image);
    }

    public static ISldWorks AttachOwned(Process process, string executable, int timeoutSeconds)
    {
        return AttachOwned(process,executable,timeoutSeconds,null);
    }

    static void Observe(Action<string,int,int,double> observer,string state,int missing,int rejected,double elapsed)
    {
        if(observer==null) return;
        try { observer(state,missing,rejected,elapsed); }
        catch(Exception error) { Console.Error.WriteLine("Attachment observer failed: "+error.GetType().Name); }
    }

    public static ISldWorks AttachOwned(Process process, string executable, int timeoutSeconds,
        Action<string,int,int,double> observer)
    {
        long created=process.StartTime.ToUniversalTime().ToFileTimeUtc();
        int session;
        using(var caller=Process.GetCurrentProcess()) session=caller.SessionId;
        int missingOwned=0,rejected=0;
        var elapsed=Stopwatch.StartNew();
        double nextSample=0;
        bool registrationObserved=false;
        string outcome="failed";
        Observe(observer,"start",0,0,0);
        try {
        while(elapsed.Elapsed.TotalSeconds<timeoutSeconds) {
            Verify(process,executable,created,session);
            object found=null;
            try {
                try { found=FindOwned(process.Id); }
                catch(COMException error) {
                    if(error.ErrorCode!=MissingObject) throw;
                    missingOwned++;
                }
                if(found!=null) {
                    if(!registrationObserved) {
                        registrationObserved=true;
                        Observe(observer,"registered",missingOwned,rejected,elapsed.Elapsed.TotalSeconds);
                    }
                    var application=found as ISldWorks;
                    if(application==null || application.GetProcessID()!=process.Id)
                        throw new InvalidOperationException("Passive COM returned another SOLIDWORKS process");
                    Verify(process,executable,created,session);
                    outcome="attached";
                    found=null;
                    return application;
                }
            } catch(COMException error) {
                if(error.ErrorCode!=CallRejected) throw;
                rejected++;
            } finally {
                if(found!=null) Marshal.ReleaseComObject(found);
            }
            if(elapsed.Elapsed.TotalSeconds>=nextSample) {
                Observe(observer,"missing",missingOwned,rejected,elapsed.Elapsed.TotalSeconds);
                nextSample=elapsed.Elapsed.TotalSeconds+5;
            }
            Thread.Sleep(200);
        }
        throw new InvalidOperationException("Owned SOLIDWORKS automation unavailable owned_rot="+missingOwned+
            " rejected_calls="+rejected+" process_exited="+process.HasExited);
        } finally { Observe(observer,outcome,missingOwned,rejected,elapsed.Elapsed.TotalSeconds); }
    }

    public static void RunOwned(Process process, string executable, string repository,
        string output, string configuration, string phase)
    {
        RunInApartment(process,executable,repository,output,configuration,phase,false);
    }

    public static void RunTangentFixture(Process process, string executable, string repository,
        string output, string request, string phase, string requestPin, string authorPin)
    {
        if(phase!="tangent-author" && phase!="tangent-reopen") throw new ArgumentException("Unknown tangent fixture phase");
        RunInApartment(process,executable,repository,output,request,phase,false,requestPin,authorPin);
    }

    public static void CheckReady(Process process, string executable)
    {
        ISldWorks application=null;
        try {
            application=AttachOwned(process,executable,120);
            if(application.GetDocumentCount()!=0)
                throw new InvalidOperationException("Startup requires an empty owned application");
        } finally {
            if(application!=null) Marshal.FinalReleaseComObject(application);
        }
    }

    public static void RunBatch(Process process, string executable, string repository,
        string output, string configuration, string phase)
    {
        RunInApartment(process,executable,repository,output,configuration,phase,true);
    }

    static void RunInApartment(Process process, string executable, string repository,
        string output, string configuration, string phase, bool batch, string tangentRequestPin=null, string tangentAuthorPin=null)
    {
        ExceptionDispatchInfo failure=null;
        var thread=new Thread(() => {
            try { RunOwnedCore(process,executable,repository,output,configuration,phase,batch,tangentRequestPin,tangentAuthorPin); }
            catch(Exception error) { failure=ExceptionDispatchInfo.Capture(error); }
        });
        thread.SetApartmentState(ApartmentState.STA);
        thread.Start();
        thread.Join();
        if(failure!=null) failure.Throw();
    }

    internal static void CollectNativeReferences()
    {
        for(int pass=0;pass<2;pass++) {
            GC.Collect();
            Marshal.CleanupUnusedObjectsInCurrentContext();
        }
    }

    static long ReadFrameHandle(ISldWorks application)
    {
        var frame=application.Frame() as IFrame;
        if(frame==null) return 0;
        try { return frame.GetHWndx64(); }
        finally { Marshal.ReleaseComObject(frame); }
    }

    static void CloseLastControl(ISldWorks application, Process process, string repository,
        Dictionary<string,object> record)
    {
        string path=Path.Combine(repository,"re","solidworks","examples",".SLDPRT","example.SLDPRT");
        application.DocumentVisible(false,1);
        int errors=0,warnings=0;
        var control=application.OpenDoc6(path,1,3,"",ref errors,ref warnings);
        if(control==null) throw new InvalidOperationException("The final read-only stock control could not open");
        string title;
        try {
            if(errors!=0 || (warnings!=0 && warnings!=2) || application.GetDocumentCount()!=1
                || !control.IsOpenedReadOnly() || !String.Equals(control.GetPathName(),path,StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("The final stock control is not the sole read-only owned document");
            title=control.GetTitle();
        } finally { Marshal.ReleaseComObject(control); }
        application.UserControlBackground=false;
        if(application.UserControlBackground || application.UserControl)
            throw new InvalidOperationException("The final stock control requires program-owned background mode");
        application.QuitDoc(title);
        if(process.HasExited) return;
        try {
            int remaining=application.GetDocumentCount();
            record["documents_after_final_quit"]=remaining;
            if(remaining==0) {
                application.ExitApp();
                record["empty_session_exit_app_requested"]=true;
            }
        } catch(COMException error) { record["post_quit_transport_error"]=error.ErrorCode; }
    }

    internal static void StopRoutine(ISldWorks application, Process process, string repository, string output)
    {
        var record=new Dictionary<string,object> {
            {"pid",process.Id},{"created",process.StartTime.ToUniversalTime().ToFileTimeUtc()},
            {"normal_exit_requested",false},{"frame_handle",0L}
        };
        try {
            if(application.GetProcessID()!=process.Id)
                throw new InvalidOperationException("Routine shutdown lost its owned application");
            int documents=application.GetDocumentCount();
            record["documents_before_close"]=documents;
            record["close_all_documents"]=documents==0 ? (object)null : application.CloseAllDocuments(true);
            record["documents_after_close"]=application.GetDocumentCount();
            if((documents!=0 && !(bool)record["close_all_documents"]) || (int)record["documents_after_close"]!=0)
                throw new InvalidOperationException("Routine shutdown could not close its scratch documents");
            CollectNativeReferences();
            record["frame_handle"]=ReadFrameHandle(application);
            CloseLastControl(application,process,repository,record);
            record["normal_exit_method"]="last_background_document";
            record["normal_exit_requested"]=true;
        } catch(Exception error) {
            record["failure"]=error.ToString();
            throw;
        } finally {
            string path=Path.Combine(output,"routine-shutdown.json");
            using(var stream=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                byte[] bytes=new UTF8Encoding(false).GetBytes(new JavaScriptSerializer().Serialize(record)+"\n");
                stream.Write(bytes,0,bytes.Length);
                stream.Flush(true);
            }
        }
    }

    static void RunOwnedCore(Process process, string executable, string repository,
        string output, string configuration, string phase, bool batch, string tangentRequestPin, string tangentAuthorPin)
    {
        ISldWorks application=null;
        Exception failure=null;
        var record=new Dictionary<string,object> {
            {"pid",process.Id},{"phase",phase},{"normal_exit_requested",false},
            {"initial_documents",null},{"background_control",false},{"cleanup_errors",new List<string>()}
        };
        var cleanup=(List<string>)record["cleanup_errors"];
        Exception cleanupFailure=null;
        try {
            application=AttachOwned(process,executable,120);
            record["initial_documents"]=application.GetDocumentCount();
            if((int)record["initial_documents"]!=0)
                throw new InvalidOperationException("Configured authoring requires an empty owned native session");
            application.UserControlBackground=true;
            record["background_control"]=application.UserControlBackground;
            if(!(bool)record["background_control"])
                throw new InvalidOperationException("The owned application did not retain background lifetime control");
            application.Visible=false;
            if(phase=="tangent-author") SolidWorksCapture.AuthorTangentFilletFixture(application,repository,output,configuration,tangentRequestPin);
            else if(phase=="tangent-reopen") SolidWorksCapture.ReopenTangentFilletFixture(application,repository,output,configuration,tangentRequestPin,tangentAuthorPin);
            else if(batch) SolidWorksCapture.RunBatch(application,repository,output,configuration,phase);
            else SolidWorksCapture.RunConfigured(application,repository,output,configuration,phase);
        } catch(Exception error) {
            failure=error;
            record["failure"]=error.ToString();
        } finally {
            if(application!=null) {
                try {
                    CollectNativeReferences();
                    if(application.GetProcessID()==process.Id && application.GetDocumentCount()==0) {
                        try { record["frame_handle"]=ReadFrameHandle(application); }
                        catch(COMException error) { record["frame_query_error"]=error.Message; }
                        if(failure==null) {
                            CloseLastControl(application,process,repository,record);
                            record["normal_exit_method"]="last_background_document";
                        } else {
                            application.ExitApp();
                            record["normal_exit_method"]="exit_app";
                        }
                        record["normal_exit_requested"]=true;
                    }
                } catch(COMException error) {
                    cleanupFailure=error;
                    cleanup.Add(error.ToString());
                } catch(Exception error) { cleanup.Add(error.ToString()); }
                try {
                    Marshal.FinalReleaseComObject(application);
                    CollectNativeReferences();
                }
                catch(Exception error) { cleanup.Add(error.ToString()); }
            }
            Directory.CreateDirectory(output);
            string diagnostic=Path.Combine(output,phase+"-native.json");
            using(var stream=new FileStream(diagnostic,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                byte[] bytes=new UTF8Encoding(false).GetBytes(new JavaScriptSerializer().Serialize(record)+"\n");
                stream.Write(bytes,0,bytes.Length);
                stream.Flush(true);
            }
        }
        if(failure!=null) throw new InvalidOperationException("Configured native phase failed "+failure.Message,failure);
        if(cleanup.Count!=0 || !(bool)record["normal_exit_requested"])
            throw new InvalidOperationException("Configured native phase cleanup did not complete normally",cleanupFailure);
    }
}
