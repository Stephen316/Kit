using System;
using System.Globalization;
using System.Numerics;

public static class BinaryNumber
{
    static int BitLength(BigInteger Value)
    {
        byte[] Bytes = Value.ToByteArray();
        int Index = Bytes.Length - 1;
        while (Index > 0 && Bytes[Index] == 0) Index--;
        int Bits = Index * 8;
        for (byte Top = Bytes[Index]; Top != 0; Top >>= 1) Bits++;
        return Bits;
    }

    public static double Parse(string Text)
    {
        bool Negative = Text[0] == '-';
        string Magnitude = Negative ? Text.Substring(1) : Text;
        string[] Parts = Magnitude.Split('e', 'E');
        int Power = Parts.Length == 2 ? int.Parse(Parts[1], CultureInfo.InvariantCulture) : 0;
        int Point = Parts[0].IndexOf('.');
        if (Point >= 0) Power -= Parts[0].Length - Point - 1;
        BigInteger Numerator = BigInteger.Parse(Parts[0].Replace(".", ""), CultureInfo.InvariantCulture);
        if (Numerator.IsZero) return BitConverter.Int64BitsToDouble(Negative ? long.MinValue : 0);
        if (Power < -4096 || Power > 4096) throw new FormatException("Capture number exponent exceeds bounds");
        BigInteger Denominator = BigInteger.One;
        if (Power >= 0) Numerator *= BigInteger.Pow(10, Power);
        else Denominator = BigInteger.Pow(10, -Power);
        int Exponent = BitLength(Numerator) - BitLength(Denominator);
        if (Exponent >= 0 ? Numerator < (Denominator << Exponent) : (Numerator << -Exponent) < Denominator) Exponent--;
        int Shift = Math.Max(Exponent - 52, -1074);
        if (Shift < 0) Numerator <<= -Shift;
        else Denominator <<= Shift;
        BigInteger Remainder;
        BigInteger Rounded = BigInteger.DivRem(Numerator, Denominator, out Remainder);
        int Compare = (Remainder << 1).CompareTo(Denominator);
        if (Compare > 0 || (Compare == 0 && !Rounded.IsEven)) Rounded++;
        if (Rounded == (BigInteger.One << 53)) { Rounded >>= 1; Shift++; }
        ulong Bits = (ulong)Rounded;
        if (Rounded >= (BigInteger.One << 52)) {
            int Biased = Shift + 1075;
            if (Biased >= 2047) throw new FormatException("Nonfinite capture number");
            Bits = ((ulong)Biased << 52) | (Bits - (1UL << 52));
        }
        if (Negative) Bits |= 1UL << 63;
        return BitConverter.Int64BitsToDouble(unchecked((long)Bits));
    }

    public static string Format(double Value)
    {
        if (double.IsNaN(Value) || double.IsInfinity(Value)) throw new FormatException("Nonfinite capture number");
        if (BitConverter.DoubleToInt64Bits(Value) == long.MinValue) return "-0.0";
        return Value.ToString("G17", CultureInfo.InvariantCulture);
    }
}
