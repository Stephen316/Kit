using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;

public sealed class CaptureJson
{
    readonly JavaScriptSerializer Structural = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
    static readonly Regex Tokens = new Regex(@"""(?:[^""\\]|\\.)*""|(?<number>-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)", RegexOptions.CultureInvariant);

    public T Deserialize<T>(string Text)
    {
        string Prefix = "KitNumericToken";
        var Strings = new List<string>();
        foreach (Match Token in Tokens.Matches(Text).Cast<Match>().Where(Item => !Item.Groups["number"].Success)) {
            Strings.Add(Structural.Deserialize<string>(Token.Value));
        }
        int SuffixLength = 0;
        while (Strings.Exists(Value => Value.StartsWith(Prefix, StringComparison.Ordinal)))
            Prefix = "KitNumericToken" + new string('X', ++SuffixLength);
        var Numbers = new Dictionary<string, object>();
        string Protected = Tokens.Replace(Text, Match => {
            if (!Match.Groups["number"].Success) return Match.Value;
            string Token = Match.Value, Key = Prefix + Numbers.Count.ToString(CultureInfo.InvariantCulture);
            int Small;
            long Large;
            object Value;
            if (Token != "-0" && int.TryParse(Token, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out Small)) Value = Small;
            else if (Token != "-0" && long.TryParse(Token, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out Large)) Value = Large;
            else Value = BinaryNumber.Parse(Token);
            Numbers.Add(Key, Value);
            return Structural.Serialize(Key);
        });
        return (T)Restore(Structural.DeserializeObject(Protected), Numbers);
    }

    static object Restore(object Value, Dictionary<string, object> Numbers)
    {
        var Text = Value as string;
        object Number;
        if (Text != null) return Numbers.TryGetValue(Text, out Number) ? Number : Text;
        var Map = Value as Dictionary<string, object>;
        if (Map != null) {
            var Result = new Dictionary<string, object>();
            foreach (var Pair in Map) Result.Add(Pair.Key, Restore(Pair.Value, Numbers));
            return Result;
        }
        var Items = Value as object[];
        if (Items != null) {
            for (int Index = 0; Index < Items.Length; Index++) Items[Index] = Restore(Items[Index], Numbers);
        }
        return Value;
    }

    public string Serialize(object Value)
    {
        var Output = new StringBuilder();
        Append(Output, Value);
        return Output.ToString();
    }

    void Append(StringBuilder Output, object Value)
    {
        if (Value is double || Value is float) {
            Output.Append(BinaryNumber.Format(Convert.ToDouble(Value, CultureInfo.InvariantCulture)));
            return;
        }
        var Map = Value as IDictionary;
        if (Map != null) {
            Output.Append('{');
            bool First = true;
            foreach (DictionaryEntry Pair in Map) {
                if (!First) Output.Append(',');
                First = false;
                Output.Append(Structural.Serialize((string)Pair.Key)).Append(':');
                Append(Output, Pair.Value);
            }
            Output.Append('}');
            return;
        }
        var Items = Value as IEnumerable;
        if (Items != null && !(Value is string)) {
            Output.Append('[');
            bool First = true;
            foreach (var Item in Items) {
                if (!First) Output.Append(',');
                First = false;
                Append(Output, Item);
            }
            Output.Append(']');
            return;
        }
        Output.Append(Structural.Serialize(Value));
    }
}
