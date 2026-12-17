// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    static string PinnedInputPath(string ConfigurationPath,string Relative)
    {
        string CaseDirectory=Path.GetDirectoryName(Path.GetFullPath(ConfigurationPath));
        var Parent=Directory.GetParent(CaseDirectory);
        if(Parent==null) throw new ArgumentException("Missing batch root");
        string Root=Parent.FullName;
        string Prefix=Root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)+Path.DirectorySeparatorChar;
        if(String.IsNullOrEmpty(Relative) || Path.IsPathRooted(Relative) || Relative.Contains('\\'))
            throw new ArgumentException("Invalid prerequisite path");
        var Current=new System.Text.StringBuilder(Root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar));
        Check((File.GetAttributes(Root)&FileAttributes.ReparsePoint)==0,"Batch root is a reparse point");
        foreach(string Part in Relative.Split('/')) {
            if(Part=="" || Part=="." || Part==".." || Part.EndsWith(".") || Part.EndsWith(" ") || Part.IndexOfAny(Path.GetInvalidFileNameChars())>=0)
                throw new ArgumentException("Invalid prerequisite path component");
            Current.Append(Path.DirectorySeparatorChar).Append(Part);
            Check((File.GetAttributes(Current.ToString())&FileAttributes.ReparsePoint)==0,"Prerequisite traverses a reparse point");
        }
        string Full=Path.GetFullPath(Current.ToString());
        if(!Full.StartsWith(Prefix,StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Prerequisite escapes batch root");
        return Full;
    }

    static void CheckPrerequisites(string ConfigurationPath)
    {
        var Case=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(ConfigurationPath));
        object Entries;
        if(!Case.TryGetValue("prerequisites",out Entries)) return;
        foreach(var Entry in Array(Entries).Cast<Dictionary<string,object>>()) {
            Check(Entry.Count==6 && new[]{"recipe","case","role","kind","file","sha256"}.All(Entry.ContainsKey),"Invalid pinned prerequisite fields");
            string Relative=TextValue(Entry,"file"), Kind=TextValue(Entry,"kind"), Pin=TextValue(Entry,"sha256");
            Check(!String.IsNullOrEmpty(TextValue(Entry,"recipe")) && !String.IsNullOrEmpty(TextValue(Entry,"case")) &&
                new[]{"component","model"}.Contains(TextValue(Entry,"role")),"Invalid prerequisite identity");
            Check(Pin.Length==64 && Pin.All(Symbol=>"0123456789abcdef".Contains(Symbol)),"Invalid prerequisite pin");
            string Full=PinnedInputPath(ConfigurationPath,Relative);
            Check((Kind=="part" && String.Equals(Path.GetExtension(Full),".SLDPRT",StringComparison.OrdinalIgnoreCase)) ||
                (Kind=="assembly" && String.Equals(Path.GetExtension(Full),".SLDASM",StringComparison.OrdinalIgnoreCase)),"Invalid prerequisite kind or extension");
            string Stem=TextValue(Entry,"recipe")+"-solidworks-baseline-";
            string Extension=Kind=="part"?".SLDPRT":".SLDASM";
            string ArchiveName=Path.GetFileName(Full);
            Check(ArchiveName==Stem+"a"+Extension || ArchiveName==Stem+"b"+Extension,"Prerequisite is not a baseline save");
            Check(File.Exists(Full) && Hash(Full)==Pin,"Prerequisite bytes differ from their pin");
        }
    }

    public static void CheckBatch(string Manifest,string Output)
    {
        var Root=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Manifest));
        Check(Root.Count==2 && Convert.ToInt32(Root["schema"])==1 && Root.ContainsKey("cases"),"Invalid native batch manifest");
        var Cases=Array(Root["cases"]).Cast<Dictionary<string,object>>().ToArray();
        Check(Cases.Length>0 && Cases.Length<=12,"Native batches require one to twelve configured cases");
        var Seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach(var Case in Cases) {
            Check(Case.Count==2 && Case.ContainsKey("configuration") && Case.ContainsKey("output"),"Invalid native batch case");
            string Destination=Path.GetFullPath(TextValue(Case,"output"));
            string ConfigurationPath=Path.GetFullPath(TextValue(Case,"configuration"));
            Check(Path.GetDirectoryName(Destination)==Path.GetFullPath(Output) && Seen.Add(Destination)
                && Path.GetDirectoryName(ConfigurationPath)==Destination && File.Exists(ConfigurationPath),"Native batch case escapes its owned directory");
            CheckConfigured(ConfigurationPath);
        }
    }

    public static void RunBatch(object Application,string Repository,string Output,string Manifest,string Phase)
    {
        CheckBatch(Manifest,Output);
        string Pin=Hash(Manifest);
        var Root=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Manifest));
        var Owned=Application as ISldWorks;
        Check(Owned!=null && (DesktopRetain ? Owned.GetDocumentCount()==DesktopRetained.Count : Owned.GetDocumentCount()==0),"Native batch requires an empty owned application");
        foreach(var Case in Array(Root["cases"]).Cast<Dictionary<string,object>>()) {
            Check((DesktopRetain ? Owned.GetDocumentCount()==DesktopRetained.Count : Owned.GetDocumentCount()==0),"Native batch retained a previous case document");
            RunConfigured(Application,Repository,TextValue(Case,"output"),TextValue(Case,"configuration"),Phase);
            CheckPrerequisites(TextValue(Case,"configuration"));
            Check((DesktopRetain ? Owned.GetDocumentCount()==DesktopRetained.Count : Owned.GetDocumentCount()==0) && Hash(Manifest)==Pin,"Native batch changed ownership or manifest");
            SolidOwner.CollectNativeReferences();
        }
    }
}
