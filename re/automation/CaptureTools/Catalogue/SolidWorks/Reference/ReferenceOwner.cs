// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Threading;
using System.Text;
using System.Security.Cryptography;
using System.Web.Script.Serialization;
using SolidWorks.Interop.sldworks;

public static class ReferenceOwner
{
    [DllImport("ole32.dll", ExactSpelling=true)]
    static extern int GetRunningObjectTable(int Reserved,out IRunningObjectTable Table);

    [DllImport("ole32.dll",CharSet=CharSet.Unicode,ExactSpelling=true)]
    static extern int CreateItemMoniker(string Separator,string Item,out IMoniker Moniker);

    static ISldWorks AttachReference(Process Owned,string Executable)
    {
        long Created=Owned.StartTime.ToUniversalTime().ToFileTimeUtc();
        int Session=Process.GetCurrentProcess().SessionId;
        var Clock=Stopwatch.StartNew();
        while(Clock.Elapsed.TotalSeconds<120) {
            SolidOwner.Verify(Owned,Executable,Created,Session);
            IRunningObjectTable Table=null; IMoniker Moniker=null; object Found=null;
            try {
                Marshal.ThrowExceptionForHR(GetRunningObjectTable(0,out Table));
                Marshal.ThrowExceptionForHR(CreateItemMoniker(null,"SolidWorks_PID_"+Owned.Id.ToString(System.Globalization.CultureInfo.InvariantCulture),out Moniker));
                Marshal.ThrowExceptionForHR(Table.GetObject(Moniker,out Found));
                var Application=Found as ISldWorks;
                if(Application==null || Application.GetProcessID()!=Owned.Id || Owned.HasExited || Owned.StartTime.ToUniversalTime().ToFileTimeUtc()!=Created)
                    throw new InvalidOperationException("Owned reference moniker returned a different application");
                Found=null;
                return Application;
            } catch(COMException Error) {
                if(Error.ErrorCode!=unchecked((int)0x800401E3) && Error.ErrorCode!=unchecked((int)0x80010001)) throw;
            } finally {
                if(Found!=null) Marshal.ReleaseComObject(Found);
                if(Moniker!=null) Marshal.ReleaseComObject(Moniker);
                if(Table!=null) Marshal.ReleaseComObject(Table);
            }
            Thread.Sleep(200);
        }
        throw new InvalidOperationException("Owned reference process did not publish its exact PID moniker");
    }

    public static long LastExitRequestTimestamp { get; private set; }

    delegate bool WindowVisitor(IntPtr Window,IntPtr Parameter);
    [DllImport("user32.dll",SetLastError=true)]
    static extern bool EnumWindows(WindowVisitor Visitor,IntPtr Parameter);
    [DllImport("user32.dll",SetLastError=true)]
    static extern bool EnumChildWindows(IntPtr Parent,WindowVisitor Visitor,IntPtr Parameter);
    [DllImport("user32.dll")]
    static extern uint GetWindowThreadProcessId(IntPtr Window,out uint ProcessId);
    [DllImport("user32.dll")]
    static extern IntPtr GetParent(IntPtr Window);
    [DllImport("user32.dll")]
    static extern IntPtr GetWindow(IntPtr Window,uint Command);
    [DllImport("user32.dll")]
    static extern bool IsWindowVisible(IntPtr Window);
    [DllImport("user32.dll")]
    static extern bool IsWindowEnabled(IntPtr Window);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]
    static extern int GetClassNameW(IntPtr Window,StringBuilder Name,int Maximum);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]
    static extern int GetWindowTextLengthW(IntPtr Window);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]
    static extern int GetWindowTextW(IntPtr Window,StringBuilder Text,int Maximum);
    [DllImport("user32.dll",SetLastError=true,ExactSpelling=true)]
    static extern IntPtr GetWindowLongPtrW(IntPtr Window,int Index);
    [DllImport("kernel32.dll",EntryPoint="SetLastError")]
    static extern void ClearLastError(uint Value);

    static string Hash(byte[] Raw)
    {
        using(var Algorithm=SHA256.Create()) return BitConverter.ToString(Algorithm.ComputeHash(Raw)).Replace("-","").ToLowerInvariant();
    }

    static Dictionary<string,object> ErrorRecord(Exception Error)
    {
        return new Dictionary<string,object> {{"known",false},{"error_type",Error.GetType().Name},
            {"hresult",Error.HResult},{"message_sha256",Hash(Encoding.UTF8.GetBytes(Error.Message))}};
    }

    static byte[] ReadBounded(string PathValue,int Maximum)
    {
        var Info=new FileInfo(PathValue);
        if(!Info.Exists || (Info.Attributes&(FileAttributes.Directory|FileAttributes.ReparsePoint))!=0 || Info.Length<1 || Info.Length>Maximum)
            throw new InvalidOperationException("Lifetime settings require bounded regular inputs");
        byte[] Raw=File.ReadAllBytes(PathValue);
        if(Raw.Length!=Info.Length || Raw.Length>Maximum) throw new InvalidOperationException("Lifetime input changed during read");
        return Raw;
    }

    static void CheckLifetimeSettings(string Output,string Manifest,string Phase,string ExpectedHash)
    {
        if(ExpectedHash==null || !System.Text.RegularExpressions.Regex.IsMatch(ExpectedHash,"\\A[0-9a-f]{64}\\z"))
            throw new InvalidOperationException("Lifetime settings digest is invalid");
        byte[] Raw=ReadBounded(Path.Combine(Output,Phase+"-lifetime-settings.json"),16384);
        if(Hash(Raw)!=ExpectedHash) throw new InvalidOperationException("Lifetime settings digest changed");
        var Json=new JavaScriptSerializer();
        var Settings=Json.DeserializeObject(Encoding.UTF8.GetString(Raw)) as Dictionary<string,object>;
        string[] Keys={"schema_version","phase","observe_lifetime","exit_wait_seconds","nominal_sample_seconds","maximum_windows","maximum_depth",
            "maximum_enumeration_visits","maximum_caption_utf16","source_revision","source_receipt_sha256","manifest_sha256"};
        if(Settings==null || Settings.Count!=Keys.Length) throw new InvalidOperationException("Lifetime settings roster changed");
        foreach(string Key in Keys) if(!Settings.ContainsKey(Key)) throw new InvalidOperationException("Lifetime settings field missing");
        if(!Object.Equals(Settings["schema_version"],1) || !Object.Equals(Settings["phase"],Phase) || !Object.Equals(Settings["observe_lifetime"],true) ||
            !Object.Equals(Settings["exit_wait_seconds"],180) || !Object.Equals(Settings["maximum_windows"],256) ||
            !Object.Equals(Settings["maximum_depth"],8) || !Object.Equals(Settings["maximum_enumeration_visits"],8192) || !Object.Equals(Settings["maximum_caption_utf16"],4096))
            throw new InvalidOperationException("Lifetime settings differ from the bounded diagnostic contract");
        var Samples=Settings["nominal_sample_seconds"] as object[]; int[] Expected={0,5,10,20,30,45,60,90,120,150,180};
        if(Samples==null || Samples.Length!=Expected.Length) throw new InvalidOperationException("Lifetime observation schedule changed");
        for(int Index=0;Index<Expected.Length;Index++) if(!Object.Equals(Samples[Index],Expected[Index])) throw new InvalidOperationException("Lifetime observation timing changed");
        var Receipt=Json.DeserializeObject(Encoding.UTF8.GetString(ReadBounded(Path.Combine(Output,"SourceReceipt.json"),4*1024*1024))) as Dictionary<string,object>;
        if(Receipt==null || !Receipt.ContainsKey("source_revision") || !Receipt.ContainsKey("manifest_sha256") ||
            !Object.Equals(Settings["source_revision"],Receipt["source_revision"]) || !Object.Equals(Settings["manifest_sha256"],Receipt["manifest_sha256"]) ||
            !Object.Equals(Settings["source_receipt_sha256"],Hash(ReadBounded(Path.Combine(Output,"SourceReceipt.json"),4*1024*1024))) ||
            !Object.Equals(Settings["manifest_sha256"],Hash(ReadBounded(Manifest,4*1024*1024))))
            throw new InvalidOperationException("Lifetime settings do not bind this exact source and manifest");
    }

    static bool OwnedAlive(Process Owned,string Executable,long Created,int Session)
    {
        Owned.Refresh();
        if(Owned.HasExited) return false;
        try { SolidOwner.Verify(Owned,Executable,Created,Session); }
        catch(Win32Exception) {
            if(Owned.HasExited) return false;
            throw;
        } catch(InvalidOperationException Error) {
            if(Owned.HasExited) return false;
            throw new InvalidOperationException("Owned lifetime observation identity changed",Error);
        }
        return true;
    }

    static bool OwnedWindow(IntPtr Window,int ProcessId)
    {
        uint Owner; return Window!=IntPtr.Zero && GetWindowThreadProcessId(Window,out Owner)!=0 && Owner==(uint)ProcessId;
    }

    static Dictionary<string,object> Primitive(Func<object> Read)
    {
        try { return new Dictionary<string,object> {{"known",true},{"value",Read()}}; }
        catch(Exception Error) { return ErrorRecord(Error); }
    }

    static void ObserveApi(ISldWorks Application,Process Owned,string Executable,long Created,int Session,string Stage,List<object> Observations)
    {
        var Record=new Dictionary<string,object> {{"stage",Stage},{"monotonic_timestamp",Stopwatch.GetTimestamp()},{"process_alive",OwnedAlive(Owned,Executable,Created,Session)}};
        Observations.Add(Record);
        if(!(bool)Record["process_alive"]) return;
        var Pid=Primitive(()=>Application.GetProcessID()); Record["process_id"]=Pid;
        if(!(bool)Pid["known"]) {
            foreach(string Key in new[]{"startup_process_completed","user_control","user_control_background","command_in_progress","visible","document_count"})
                Record[Key]=new Dictionary<string,object> {{"known",false},{"status","not_queried_without_confirmed_application_pid"}};
            return;
        }
        if(!Object.Equals(Pid["value"],Owned.Id)) throw new InvalidOperationException("Lifetime getter returned another process identity");
        Record["startup_process_completed"]=Primitive(()=>Application.StartupProcessCompleted);
        Record["user_control"]=Primitive(()=>Application.UserControl);
        Record["user_control_background"]=Primitive(()=>Application.UserControlBackground);
        Record["command_in_progress"]=Primitive(()=>Application.CommandInProgress);
        Record["visible"]=Primitive(()=>Application.Visible);
        Record["document_count"]=Primitive(()=>Application.GetDocumentCount());
        OwnedAlive(Owned,Executable,Created,Session);
    }

    static Dictionary<string,object> ReadWindow(IntPtr Window,int Depth,Process Owned,string Executable,long Created,int Session)
    {
        if(!OwnedAlive(Owned,Executable,Created,Session) || !OwnedWindow(Window,Owned.Id)) return null;
        var Name=new StringBuilder(256); ClearLastError(0); int NameLength=GetClassNameW(Window,Name,Name.Capacity); int NameError=Marshal.GetLastWin32Error();
        var Row=new Dictionary<string,object> {{"handle",Window.ToInt64()},{"depth",Depth},{"class_known",NameLength>0 && NameLength<Name.Capacity-1},
            {"class_length",NameLength},{"class_sha256",NameLength>0 ? Hash(Encoding.UTF8.GetBytes(Name.ToString())) : null},{"class_error",NameLength==0 ? (object)NameError : null},
            {"dialog_class",NameLength>0 ? (object)(Name.ToString()=="#32770") : null}};
        if(!OwnedWindow(Window,Owned.Id)) return null;
        Row["visible"]=IsWindowVisible(Window); Row["enabled"]=IsWindowEnabled(Window);
        foreach(int Index in new[]{-16,-20}) {
            ClearLastError(0); IntPtr Value=GetWindowLongPtrW(Window,Index); int Error=Marshal.GetLastWin32Error();
            Row[Index==-16 ? "style" : "extended_style"]=Value!=IntPtr.Zero || Error==0 ? (object)unchecked((uint)Value.ToInt64()) : null;
            Row[Index==-16 ? "style_error" : "extended_style_error"]=Value==IntPtr.Zero && Error!=0 ? (object)Error : null;
        }
        IntPtr Parent=GetParent(Window),Owner=GetWindow(Window,4);
        Row["parent_handle"]=OwnedWindow(Parent,Owned.Id) ? (object)Parent.ToInt64() : null;
        Row["owner_handle"]=OwnedWindow(Owner,Owned.Id) ? (object)Owner.ToInt64() : null;
        Row["owned_owner_enabled"]=OwnedWindow(Owner,Owned.Id) ? (object)IsWindowEnabled(Owner) : null;
        bool CaptionEligible=Depth==0 && Row["style"]!=null && (((uint)Row["style"])&0x40000000)==0;
        Row["caption_status"]=Row["style"]==null ? "style_unknown" : CaptionEligible ? "unknown" : "child_text_not_read";
        if(CaptionEligible && OwnedWindow(Window,Owned.Id)) {
            ClearLastError(0); int Declared=GetWindowTextLengthW(Window); int LengthError=Marshal.GetLastWin32Error();
            Row["caption_reported_length"]=Declared;
            if(Declared<0 || (Declared==0 && LengthError!=0)) { Row["caption_status"]="length_error"; Row["caption_error"]=LengthError; }
            else if(Declared>4096) Row["caption_status"]="exceeds_limit";
            else if(OwnedWindow(Window,Owned.Id)) {
                var Caption=new StringBuilder(4097); ClearLastError(0); int Count=GetWindowTextW(Window,Caption,Caption.Capacity); int TextError=Marshal.GetLastWin32Error();
                Row["caption_length"]=Count;
                Row["caption_status"]=Count==0 && TextError!=0 ? "read_error" : Count>=4096 ? "possibly_truncated" : "hashed";
                Row["caption_error"]=Count==0 && TextError!=0 ? (object)TextError : null;
                Row["caption_sha256"]=Count<4096 && (Count!=0 || TextError==0) ? Hash(Encoding.UTF8.GetBytes(Caption.ToString())) : null;
            }
        }
        return OwnedAlive(Owned,Executable,Created,Session) && OwnedWindow(Window,Owned.Id) ? Row : null;
    }

    public static Dictionary<string,object> ObserveWindows(Process Owned,string Executable,long Created,int Session)
    {
        var Rows=new List<object>(); var Roots=new List<IntPtr>(); var Seen=new HashSet<IntPtr>(); int Visits=0; bool Limited=false,DepthLimited=false;
        var Result=new Dictionary<string,object> {{"windows",Rows},{"maximum_windows",256},{"maximum_depth",8},{"maximum_enumeration_visits",8192}};
        try {
            if(!OwnedAlive(Owned,Executable,Created,Session)) { Result["status"]="process_exited"; return Result; }
            Exception CallbackFailure=null;
            WindowVisitor Top=delegate(IntPtr Window,IntPtr Parameter) {
                try {
                    if(++Visits>8192 || Roots.Count>=256) { Limited=true; return false; }
                    if(OwnedWindow(Window,Owned.Id)) Roots.Add(Window);
                    return true;
                } catch(Exception Error) { CallbackFailure=Error; return false; }
            };
            ClearLastError(0); bool Enumerated=EnumWindows(Top,IntPtr.Zero); int EnumerationError=Marshal.GetLastWin32Error();
            if(CallbackFailure!=null) throw CallbackFailure;
            if(!Enumerated && !Limited) throw new Win32Exception(EnumerationError);
            foreach(IntPtr Root in Roots) {
                if(Rows.Count>=256 || Visits>=8192) { Limited=true; break; }
                var TopRow=ReadWindow(Root,0,Owned,Executable,Created,Session); if(TopRow!=null) { Rows.Add(TopRow); Seen.Add(Root); }
                WindowVisitor Child=delegate(IntPtr Window,IntPtr Parameter) {
                    try {
                        if(++Visits>8192 || Rows.Count>=256) { Limited=true; return false; }
                        if(!OwnedWindow(Window,Owned.Id) || !Seen.Add(Window)) return true;
                        int Depth=1; IntPtr Parent=GetParent(Window);
                        while(Parent!=Root && Parent!=IntPtr.Zero && Depth<=8) { if(!OwnedWindow(Parent,Owned.Id)) return true; Parent=GetParent(Parent); Depth++; }
                        if(Depth>8) { DepthLimited=true; return true; }
                        if(Parent!=Root) return true;
                        var Row=ReadWindow(Window,Depth,Owned,Executable,Created,Session); if(Row!=null) Rows.Add(Row);
                        return true;
                    } catch(Exception Error) { CallbackFailure=Error; return false; }
                };
                EnumChildWindows(Root,Child,IntPtr.Zero);
                if(CallbackFailure!=null) throw CallbackFailure;
            }
            Result["status"]=OwnedAlive(Owned,Executable,Created,Session) ? "observed" : "process_exited";
        } catch(Exception Error) { Result["status"]=Error.Message=="Owned lifetime observation identity changed" ? "identity_failed" : "observation_failed"; Result["error"]=ErrorRecord(Error); }
        Result["pid_only_visits"]=Visits; Result["window_limit_reached"]=Limited; Result["depth_limit_reached"]=DepthLimited;
        return Result;
    }

    public static void Run(Process Process,string Executable,string Repository,string Output,string Manifest,string Phase,bool ObserveLifetime=false,string LifetimeSettingsHash=null)
    {
        LastExitRequestTimestamp=0;
        if(ObserveLifetime) CheckLifetimeSettings(Output,Manifest,Phase,LifetimeSettingsHash);
        else if(!String.IsNullOrEmpty(LifetimeSettingsHash)) throw new InvalidOperationException("Lifetime settings require explicit diagnostic mode");
        long Created=Process.StartTime.ToUniversalTime().ToFileTimeUtc(); int Session=System.Diagnostics.Process.GetCurrentProcess().SessionId;
        var Observations=new List<object>();
        ISldWorks Application=null; Exception Failure=null;
        var Errors=new List<string>();
        var Record=new Dictionary<string,object> {{"pid",Process.Id},{"phase",Phase},{"initial_documents",null},
            {"background_control",false},{"normal_exit_requested",false},{"cleanup_errors",Errors}};
        if(ObserveLifetime) { Record["lifetime_settings_sha256"]=LifetimeSettingsHash; Record["lifetime_api_observations"]=Observations; }
        try {
            Application=AttachReference(Process,Executable);
            if(ObserveLifetime) ObserveApi(Application,Process,Executable,Created,Session,"after_attachment",Observations);
            Record["initial_documents"]=Application.GetDocumentCount();
            if((int)Record["initial_documents"]!=0) throw new InvalidOperationException("Candidate requires an empty owned native session");
            Application.UserControlBackground=true; Record["background_control"]=Application.UserControlBackground;
            if(!(bool)Record["background_control"]) throw new InvalidOperationException("Native background lifetime control did not persist");
            Application.Visible=false;
            if(ObserveLifetime) ObserveApi(Application,Process,Executable,Created,Session,"before_capture_call",Observations);
            SolidWorksCapture.RunReference(Application,Repository,Output,Manifest,Phase);
        } catch(Exception Error) { Failure=Error; Record["failure"]=Error.ToString(); }
        finally {
            if(Application!=null) {
                if(ObserveLifetime) {
                    try { ObserveApi(Application,Process,Executable,Created,Session,"after_phase_or_failure",Observations); }
                    catch(Exception Error) { Record["lifetime_observation_failure"]=ErrorRecord(Error); if(Failure==null) Failure=Error; }
                }
                try { if(Application.GetProcessID()==Process.Id && Application.GetDocumentCount()==0) {
                    if(ObserveLifetime) {
                        ObserveApi(Application,Process,Executable,Created,Session,"before_exit_request",Observations);
                        var Windows=ObserveWindows(Process,Executable,Created,Session); Record["pre_exit_windows"]=Windows;
                        if(Object.Equals(Windows["status"],"identity_failed")) throw new InvalidOperationException("Owned lifetime observation identity changed");
                        LastExitRequestTimestamp=Stopwatch.GetTimestamp(); Record["exit_request_timestamp"]=LastExitRequestTimestamp; Record["monotonic_frequency"]=Stopwatch.Frequency;
                    }
                    Application.ExitApp(); Record["normal_exit_requested"]=true;
                }} catch(Exception Error) { Errors.Add(Error.ToString()); }
                try { Marshal.FinalReleaseComObject(Application); } catch(Exception Error) { Errors.Add(Error.ToString()); }
            }
            Directory.CreateDirectory(Output);
            using(var Stream=new FileStream(Path.Combine(Output,Phase+"-native.json"),FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                byte[] Raw=new UTF8Encoding(false).GetBytes(new JavaScriptSerializer().Serialize(Record)+"\n");
                Stream.Write(Raw,0,Raw.Length); Stream.Flush(true);
            }
        }
        if(Failure!=null) throw new InvalidOperationException("Reference phase failed: "+Failure.Message,Failure);
        if(Errors.Count!=0 || !(bool)Record["normal_exit_requested"]) throw new InvalidOperationException("Candidate native cleanup did not complete normally");
    }
}
