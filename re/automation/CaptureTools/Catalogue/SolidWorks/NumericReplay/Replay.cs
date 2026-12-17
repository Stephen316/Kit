using System;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using System.Threading;
using System.Web.Script.Serialization;
using System.Reflection;

public static class NumericReplay
{
    public static void Main(string[] Args)
    {
        string Directory = AppDomain.CurrentDomain.BaseDirectory;
        string InputPath = Path.Combine(Directory, "Input.json");
        string OutputPath = Path.Combine(Directory, "Output.json");
        if (Args.Length != 3 || !String.Equals(Path.GetFullPath(Args[0]), InputPath, StringComparison.OrdinalIgnoreCase)
            || !String.Equals(Path.GetFullPath(Args[1]), OutputPath, StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Replay input and output must be the fixed files beside the executable");
        Thread.CurrentThread.CurrentCulture = CultureInfo.GetCultureInfo(Args[2]);
#if LEGACY
        var Json = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
#elif CAPTURE
        var Json = (CaptureJson)typeof(SolidWorksCapture).GetField("Json", BindingFlags.NonPublic | BindingFlags.Static).GetValue(null);
#else
        var Json = new CaptureJson();
#endif
        var Input = Json.Deserialize<Dictionary<string, object>>(File.ReadAllText(InputPath));
        object ValueList;
        if (!Input.TryGetValue("values", out ValueList)) {
            File.WriteAllText(OutputPath, Json.Serialize(Json.Deserialize<Dictionary<string, object>>(Json.Serialize(Input))));
            return;
        }
        var Values = (System.Collections.IEnumerable)ValueList;
        var Recorded = new List<object>();
        var Bits = new List<string>();
        foreach (var Value in Values) {
#if CAPTURE
            double Number = (double)typeof(SolidWorksCapture).GetMethod("NumberValue", BindingFlags.NonPublic | BindingFlags.Static)
                .Invoke(null, new object[] { new Dictionary<string, object> { { "value", Value } }, "value" });
#else
            double Number = Convert.ToDouble(Value, CultureInfo.InvariantCulture);
#endif
            Bits.Add(BitConverter.DoubleToInt64Bits(Number).ToString("x16"));
            Recorded.Add(new Dictionary<string, object> { { "value", Number } });
        }
        var Row = new Dictionary<string, object> { { "edits", Recorded }, { "bits", Bits }, { "payload", Input["payload"] } };
#if CAPTURE
        var Write = typeof(SolidWorksCapture).GetMethod("Write", BindingFlags.NonPublic | BindingFlags.Static);
        Write.Invoke(null, new object[] { OutputPath, Row });
        string First = File.ReadAllText(OutputPath);
#else
        string First = Json.Serialize(Row);
#endif
        var Reopened = Json.Deserialize<Dictionary<string, object>>(First);
#if CAPTURE
        Write.Invoke(null, new object[] { OutputPath, Reopened });
#else
        File.WriteAllText(OutputPath, Json.Serialize(Reopened));
#endif
    }
}
