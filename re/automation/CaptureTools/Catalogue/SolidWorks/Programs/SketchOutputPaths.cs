// SPDX-License-Identifier: MIT
using System;
using System.IO;

public static class SketchOutputPaths
{
    public static string Child(string root, string name)
    {
        if (String.IsNullOrEmpty(root) || !Path.IsPathRooted(root) ||
            !(root.StartsWith(@"\\", StringComparison.Ordinal) ||
              (root.Length >= 3 && Char.IsLetter(root[0]) && root[1] == ':' &&
               (root[2] == Path.DirectorySeparatorChar || root[2] == Path.AltDirectorySeparatorChar))) ||
            String.IsNullOrEmpty(name) || name == "." || name == ".." ||
            name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 ||
            name.IndexOf(Path.DirectorySeparatorChar) >= 0 ||
            name.IndexOf(Path.AltDirectorySeparatorChar) >= 0 ||
            name.EndsWith(".", StringComparison.Ordinal) || name.EndsWith(" ", StringComparison.Ordinal))
            throw new ArgumentException("Output requires an absolute directory and a single file name");
        string directory = Path.GetFullPath(root);
        if (!Directory.Exists(directory)) throw new DirectoryNotFoundException(directory);
        var cursor = new DirectoryInfo(directory);
        while (cursor != null) {
            if ((cursor.Attributes & FileAttributes.ReparsePoint) != 0)
                throw new IOException("Output directory contains a reparse point");
            cursor = cursor.Parent;
        }
        string prefix = directory.EndsWith(Path.DirectorySeparatorChar.ToString(), StringComparison.Ordinal) ||
            directory.EndsWith(Path.AltDirectorySeparatorChar.ToString(), StringComparison.Ordinal)
            ? directory : String.Concat(directory, Path.DirectorySeparatorChar);
        string result = Path.GetFullPath(String.Concat(prefix, name));
        if (!result.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
            throw new IOException("Output escapes its directory");
        if ((File.Exists(result) || Directory.Exists(result)) && (File.GetAttributes(result) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("Output target is a reparse point");
        return result;
    }
}
