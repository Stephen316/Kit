// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

public sealed class AttachDiagnostics
{
    readonly Process process;
    readonly string path, nonce, phase;
    readonly long created;
    Thread rotThread;
    Dictionary<string,object> rotResult;
    readonly object rotLock=new object();
    bool disabled;
    public Action<string,int,int,double> Callback { get { return Observe; } }

    [StructLayout(LayoutKind.Sequential)]
    struct MemoryStatus {
        public uint length, load;
        public ulong physical, availablePhysical, commitLimit, availableCommit, virtualTotal, availableVirtual, extended;
    }
    delegate bool WindowVisitor(IntPtr window, IntPtr parameter);
    [StructLayout(LayoutKind.Sequential)]
    struct Performance {
        public uint size;
        public UIntPtr commitTotal, commitLimit, commitPeak, physicalTotal, physicalAvailable, systemCache,
            kernelTotal, kernelPaged, kernelNonpaged, pageSize;
        public uint handles, processes, threads;
    }
    [DllImport("psapi.dll",SetLastError=true)] static extern bool GetPerformanceInfo(out Performance info,uint size);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool GlobalMemoryStatusEx(ref MemoryStatus memory);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] static extern IntPtr GetProcessWindowStation();
    [DllImport("user32.dll", SetLastError=true)] static extern IntPtr GetThreadDesktop(uint thread);
    [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool GetUserObjectInformationW(IntPtr handle,int index,StringBuilder buffer,int length,out int needed);
    [DllImport("user32.dll", SetLastError=true)] static extern bool EnumWindows(WindowVisitor visitor,IntPtr parameter);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window,out uint pid);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowTextW(IntPtr window,StringBuilder text,int length);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassNameW(IntPtr window,StringBuilder text,int length);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr window);
    [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr window);
    [DllImport("ole32.dll")] static extern int GetRunningObjectTable(int reserved,out IRunningObjectTable table);
    [DllImport("ole32.dll")] static extern int CreateBindCtx(int reserved,out IBindCtx context);

    public AttachDiagnostics(Process owned,string output,string identityNonce,string identityPhase)
    {
        process=owned; path=output; nonce=identityNonce; phase=identityPhase;
        created=owned.StartTime.ToUniversalTime().ToFileTimeUtc();
    }

    static object ObjectName(IntPtr handle)
    {
        var buffer=new StringBuilder(1024); int needed;
        if(handle==IntPtr.Zero || !GetUserObjectInformationW(handle,2,buffer,buffer.Capacity*2,out needed))
            return new Dictionary<string,object>{{"win32_error",Marshal.GetLastWin32Error()}};
        return buffer.ToString();
    }

    Dictionary<string,object> Memory()
    {
        var memory=new MemoryStatus(); memory.length=(uint)Marshal.SizeOf(memory);
        if(!GlobalMemoryStatusEx(ref memory)) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        Performance info;
        if(!GetPerformanceInfo(out info,(uint)Marshal.SizeOf(typeof(Performance))))
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        ulong page=info.pageSize.ToUInt64();
        process.Refresh();
        return new Dictionary<string,object>{{"available_physical_bytes",memory.availablePhysical},
            {"physical_bytes",memory.physical},{"commit_limit_bytes",info.commitLimit.ToUInt64()*page},
            {"available_commit_bytes",(info.commitLimit.ToUInt64()-info.commitTotal.ToUInt64())*page},
            {"commit_total_bytes",info.commitTotal.ToUInt64()*page},{"working_set_bytes",process.WorkingSet64},
            {"private_bytes",process.PrivateMemorySize64},{"cpu_seconds",process.TotalProcessorTime.TotalSeconds},
            {"handles",process.HandleCount},{"threads",process.Threads.Count}};
    }

    Dictionary<string,object> Desktop()
    {
        var threads=new List<object>();
        foreach(ProcessThread thread in process.Threads) {
            using(thread) {
                if(threads.Count==256) break;
                threads.Add(new Dictionary<string,object>{{"tid",thread.Id},
                    {"desktop",ObjectName(GetThreadDesktop((uint)thread.Id))}});
            }
        }
        return new Dictionary<string,object>{{"caller_station",ObjectName(GetProcessWindowStation())},
            {"caller_desktop",ObjectName(GetThreadDesktop(GetCurrentThreadId()))},
            {"owned_thread_desktops",threads},{"owned_station","not queried: no cross-process station API"},
            {"threads_truncated",process.Threads.Count>256}};
    }

    Dictionary<string,object> Windows()
    {
        var windows=new List<object>(); bool truncated=false;
        bool complete=EnumWindows(delegate(IntPtr window,IntPtr ignored) {
            uint pid; uint tid=GetWindowThreadProcessId(window,out pid);
            if(pid!=(uint)process.Id) return true;
            if(windows.Count==128) { truncated=true; return false; }
            var title=new StringBuilder(1024); var kind=new StringBuilder(256);
            int copied=GetWindowTextW(window,title,title.Capacity);
            GetClassNameW(window,kind,kind.Capacity);
            windows.Add(new Dictionary<string,object>{{"handle",window.ToInt64()},{"tid",tid},
                {"title",title.ToString()},{"title_may_be_truncated",copied==title.Capacity-1},
                {"class",kind.ToString()},{"visible",IsWindowVisible(window)},{"enabled",IsWindowEnabled(window)}});
            return true;
        },IntPtr.Zero);
        return new Dictionary<string,object>{{"items",windows},{"truncated",truncated},
            {"enumeration_complete",complete},{"scope","caller desktop top-level owned windows only"}};
    }

    static void ReleaseRot(object value,List<object> failures)
    {
        if(value==null) return;
        try { Marshal.ReleaseComObject(value); }
        catch(InvalidComObjectException error) { failures.Add(new Dictionary<string,object>{{"error_type",error.GetType().Name},{"hresult",error.HResult}}); }
        catch(ArgumentException error) { failures.Add(new Dictionary<string,object>{{"error_type",error.GetType().Name},{"hresult",error.HResult}}); }
        catch(COMException error) { failures.Add(new Dictionary<string,object>{{"error_type",error.GetType().Name},{"hresult",error.HResult}}); }
    }

    void ReadRot()
    {
        var result=new Dictionary<string,object>{{"at",DateTime.UtcNow.ToString("o")}};
        var names=new List<object>(); var releaseErrors=new List<object>(); IRunningObjectTable table=null; IEnumMoniker enumerator=null; IBindCtx context=null;
        try {
            Marshal.ThrowExceptionForHR(GetRunningObjectTable(0,out table));
            Marshal.ThrowExceptionForHR(CreateBindCtx(0,out context));
            if(table==null || context==null) throw new InvalidOperationException("ROT services returned null");
            table.EnumRunning(out enumerator);
            var item=new IMoniker[1]; bool truncated=false; int characters=0;
            while(enumerator.Next(1,item,IntPtr.Zero)==0) {
                try {
                    if(names.Count==4096) { truncated=true; break; }
                    string name; item[0].GetDisplayName(context,null,out name);
                    if(name.Length>8192) { name=name.Substring(0,8192); truncated=true; }
                    characters+=name.Length;
                    if(characters>524288) { truncated=true; break; }
                    names.Add(name);
                } finally { ReleaseRot(item[0],releaseErrors); item[0]=null; }
            }
            result["names"]=names; result["truncated"]=truncated; result["status"]="complete";
        } catch(Exception error) { result["status"]="error"; result["hresult"]=error.HResult; result["names"]=names; }
        finally {
            ReleaseRot(enumerator,releaseErrors);
            ReleaseRot(context,releaseErrors);
            ReleaseRot(table,releaseErrors);
            if(releaseErrors.Count!=0) result["release_errors"]=releaseErrors;
        }
        lock(rotLock) rotResult=result;
    }

    object Rot()
    {
        if(rotThread==null) {
            lock(rotLock) rotResult=null;
            rotThread=new Thread(ReadRot); rotThread.IsBackground=true;
            rotThread.SetApartmentState(ApartmentState.STA); rotThread.Start();
        }
        if(!rotThread.Join(250)) return new Dictionary<string,object>{{"status","pending"},{"budget_ms",250},
            {"reason","display-name enumeration exceeded observation budget; no additional thread started"}};
        rotThread=null;
        lock(rotLock) return rotResult;
    }

    public void Observe(string state,int missing,int rejected,double elapsed)
    {
        if(disabled) return;
        try {
            var row=new Dictionary<string,object>{{"schema_version",1},{"at",DateTime.UtcNow.ToString("o")},
                {"pid",process.Id},{"created",created},{"nonce",nonce},{"phase",phase},{"state",state},
                {"owned_rot",missing},{"rejected_calls",rejected},{"attach_elapsed_seconds",elapsed},
                {"caller_apartment",Thread.CurrentThread.GetApartmentState().ToString()},
                {"process_exited",process.HasExited},{"moniker","SolidWorks_PID_"+process.Id},
                {"start_to_observation_seconds",(DateTime.UtcNow-process.StartTime.ToUniversalTime()).TotalSeconds}};
            using(var caller=Process.GetCurrentProcess()) row["caller_session"]=caller.SessionId;
            row["owned_session"]=process.SessionId;
            foreach(var probe in new string[]{"memory","desktop","windows","rot"}) {
                try {
                    row[probe]=probe=="memory"?(object)Memory():probe=="desktop"?Desktop():probe=="windows"?Windows():Rot();
                } catch(Exception error) { row[probe]=new Dictionary<string,object>{{"error_type",error.GetType().Name},{"hresult",error.HResult}}; }
            }
            using(var stream=new FileStream(path,state=="start"?FileMode.CreateNew:FileMode.Append,FileAccess.Write,FileShare.Read)) {
                byte[] bytes=new UTF8Encoding(false).GetBytes(new JavaScriptSerializer(){MaxJsonLength=4194304}.Serialize(row)+"\n");
                stream.Write(bytes,0,bytes.Length); stream.Flush(true);
            }
        } catch(Exception error) {
            disabled=true;
            Console.Error.WriteLine("Attachment diagnostics disabled: "+error.GetType().Name+" hresult="+error.HResult);
        }
    }
}
