// SPDX-License-Identifier: MIT
using System;
using System.IO;

public static class SketchOutputPaths
{
    public static string Child(string root, string name)
    {
        const string invalidPath = "Output requires an absolute directory and a single file name";
        if (String.IsNullOrEmpty(root) || !Path.IsPathRooted(root))
            throw new ArgumentException(invalidPath);
        bool networkRoot = root.StartsWith(@"\\", StringComparison.Ordinal);
        bool drivePrefix = root.Length >= 3 && Char.IsLetter(root[0]) && root[1] == ':';
        bool driveRoot = drivePrefix &&
            (root[2] == Path.DirectorySeparatorChar || root[2] == Path.AltDirectorySeparatorChar);
        if (!networkRoot && !driveRoot)
            throw new ArgumentException(invalidPath);
        if (String.IsNullOrEmpty(name) || name == "." || name == "..")
            throw new ArgumentException(invalidPath);
        if (name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 ||
            name.IndexOf(Path.DirectorySeparatorChar) >= 0 ||
            name.IndexOf(Path.AltDirectorySeparatorChar) >= 0)
            throw new ArgumentException(invalidPath);
        if (name.EndsWith(".", StringComparison.Ordinal) || name.EndsWith(" ", StringComparison.Ordinal))
            throw new ArgumentException(invalidPath);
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
