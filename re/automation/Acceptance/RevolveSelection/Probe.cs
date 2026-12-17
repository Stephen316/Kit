using System;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;

namespace SolidWorks.Interop.sldworks {
    public class Feature { public string Name { get; set; } }
    public class IFeature {
        public readonly List<int> Marks = new List<int>();
        public bool Select2(bool append, int mark) { Marks.Add(mark); return true; }
    }
    public class Manager {
        public IFeature Profile;
        public bool ReturnNull;
        public bool Called;
        public Feature FeatureRevolve2(params object[] args) {
            if (Profile.Marks.Count != 1 || Profile.Marks[0] != 0)
                throw new InvalidOperationException("revolution requires one profile selection at mark zero");
            Called = true;
            return ReturnNull ? null : new Feature();
        }
    }
    public class IModelDoc2 {
        public Manager FeatureManager = new Manager();
        public void ClearSelection2(bool all) { FeatureManager.Profile.Marks.Clear(); }
    }
}

public sealed partial class SolidWorksCapture {
    sealed class Serializer { public string Serialize(object value) { return "probe"; } }
    static readonly Serializer Json = new Serializer();
    static Dictionary<string,object> MapValue(object value) { return (Dictionary<string,object>)value; }
    static string TextValue(Dictionary<string,object> value, string key) { return (string)value[key]; }
    static double Radians(Dictionary<string,object> value, string key) { return 1; }
    static double Millimetres(Dictionary<string,object> value, string key) { return 1; }
    static void Check(bool value, string message) { if (!value) throw new InvalidOperationException(message); }
    static object[] RevolutionSelection(IModelDoc2 document) { return new object[]{document.FeatureManager.Profile.Marks[0]}; }
    object RevolutionProbe(IModelDoc2 document, IFeature profile, object[] selection, Func<bool,Feature> revolve) {
        if (selection.Length != 1 || (int)selection[0] != 0) throw new InvalidOperationException("selection receipt changed");
        return selection;
    }
    static Dictionary<string,object> Operation(string effect, bool thin) {
        return new Dictionary<string,object> {
            {"end",new Dictionary<string,object>{{"kind","blind"}}}, {"thin",thin ? new Dictionary<string,object>{{"side","one"}} : null},
            {"effect",effect}, {"feature_name","Revolution"}
        };
    }
    public static void Main() {
        foreach (string effect in new[]{"join","cut"}) foreach (bool thin in new[]{false,true}) foreach (bool fail in new[]{false,true}) {
            var profile = new IFeature(); var doc = new IModelDoc2(); doc.FeatureManager.Profile = profile; doc.FeatureManager.ReturnNull = fail;
            try {
                new SolidWorksCapture().RevolveProgram(doc,profile,Operation(effect,thin),false);
                if (fail) throw new InvalidOperationException("missing failure");
            } catch (InvalidOperationException error) {
                if (!fail || error.Message != "Create typed revolution" || !error.Data.Contains("revolution_probe")) throw;
            }
            if (!doc.FeatureManager.Called) throw new InvalidOperationException("feature manager not called");
        }
        Console.WriteLine("profile-only selection and failure receipt passed for eight process cases");
    }
}
