// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed partial class SolidWorksCapture
{
    static void EditDefinition<T>(IModelDoc2 doc, IFeature feature, string label,
        Func<T, IModelDoc2, object, bool> access, Action<T> release, Action<T> write,
        Func<T, object[]> read, object[] requested, object component = null, Action editDriver = null,
        bool readScalarWithoutSelections = false) where T : class
    {
        var data = NativeCast<T>(feature.GetDefinition());
        bool committed = false;
        bool accessed = false;
        try
        {
            accessed = access(data, doc, component);
            if (accessed)
            {
                write(data);
                committed = feature.ModifyDefinition(data, doc, component);
                Check(committed, label + ": ModifyDefinition failed for " + Json.Serialize(requested));
            }
            else Check(readScalarWithoutSelections && editDriver != null, label + ": access selections");
        }
        finally
        {
            if (!committed) release(data);
        }

        doc.ClearSelection2(true);
        Rebuild(doc);
        Func<object[]> readCurrent = () => readScalarWithoutSelections
            ? read(NativeCast<T>(feature.GetDefinition()))
            : ReadDefinition(feature, doc, component, label, access, release, read);
        object[] actual = readCurrent();
        if (editDriver != null && !DefinitionValuesMatch(requested, actual))
        {
            editDriver();
            actual = readCurrent();
        }
        VerifyDefinitionValues(label, requested, actual);
        bool warning;
        int error = feature.GetErrorCode2(out warning);
        Check(error == 0 || warning, label + ": feature error " + error + ", read back " + Json.Serialize(actual));
    }

    static object[] ReadDefinition<T>(IFeature feature, IModelDoc2 doc, object component, string label,
        Func<T, IModelDoc2, object, bool> access, Action<T> release, Func<T, object[]> read) where T : class
    {
        var saved = NativeCast<T>(feature.GetDefinition());
        try
        {
            Check(access(saved, doc, component), label + ": access readback selections");
            return read(saved);
        }
        finally { release(saved); }
    }

    static void VerifyDefinitionValues(string label, object[] requested, object[] actual)
    {
        Check(DefinitionValuesMatch(requested, actual),
            label + ": requested " + Json.Serialize(requested) + ", read back " + Json.Serialize(actual));
    }

    static bool DefinitionValuesMatch(object[] requested, object[] actual)
    {
        return requested.Length == actual.Length && requested.Zip(actual, DefinitionValueMatches).All(value => value);
    }

    static bool DefinitionValueMatches(object requested, object actual)
    {
        if (requested is double && actual is double)
            return Math.Abs((double)requested - (double)actual) < 1e-9;
        if (requested is double[] && actual is double[])
        {
            var left = (double[])requested;
            var right = (double[])actual;
            return left.Length == right.Length && left.Zip(right, (a, b) => Math.Abs(a - b) < 1e-9).All(value => value);
        }
        return Equals(requested, actual);
    }

    static void EditDefinitionDimension(IModelDoc2 doc, IFeature[] owners, string label,
        Func<double> read, double requested, string parameterName = null, Action writeWithoutDriver = null)
    {
        double old = read();
        if (DefinitionValueMatches(requested, old)) return;
        var candidates = new List<IDimension>();
        foreach (var owner in owners)
        {
            candidates.AddRange(Dimensions(owner));
            if (parameterName != null)
            {
                var parameter = owner.Parameter(parameterName) as IDimension;
                if (parameter != null) candidates.Add(parameter);
            }
        }
        var drivers = candidates.Where(dimension =>
                dimension.DrivenState == (int)swDimensionDrivenState_e.swDimensionDriving &&
                DefinitionValueMatches(old, dimension.SystemValue))
            .GroupBy(dimension => dimension.FullName).Select(group => group.First()).ToArray();
        var named = drivers.Where(dimension => string.Equals(parameterName, dimension.Name, StringComparison.OrdinalIgnoreCase)).ToArray();
        if (named.Length != 0) drivers = named;
        if (drivers.Length == 0 && writeWithoutDriver != null)
        {
            writeWithoutDriver();
            VerifyDefinitionValues(label, new object[] { requested }, new object[] { read() });
            return;
        }
        Check(drivers.Length == 1, label + ": requested " + requested + ", read back " + old +
            ", matching drivers " + drivers.Length + " of " +
            string.Join(", ", candidates.Select(item => item.FullName + "=" + item.SystemValue)));
        SetDrivingDimension(doc, drivers[0], label, requested);
        VerifyDefinitionValues(label, new object[] { requested }, new object[] { read() });
    }
    static void SetDrivingDimension(IModelDoc2 doc, IDimension dimension, string label, double requested)
    {
        int state = dimension.DrivenState;
        Check(state == (int)swDimensionDrivenState_e.swDimensionDriving,
            label + ": driver " + dimension.FullName + " state " + state + ", requested " + requested + ", read back " + dimension.SystemValue);
        int status = dimension.SetSystemValue3(requested, (int)swSetValueInConfiguration_e.swSetValue_InThisConfiguration, null);
        Check(status == (int)swSetValueReturnStatus_e.swSetValue_Successful,
            label + ": driver " + dimension.FullName + " state " + state + " status " + status +
            ", requested " + requested + ", read back " + dimension.SystemValue);
        Rebuild(doc);
        double actual = dimension.SystemValue;
        state = dimension.DrivenState;
        Check(status == (int)swSetValueReturnStatus_e.swSetValue_Successful &&
            state == (int)swDimensionDrivenState_e.swDimensionDriving && DefinitionValueMatches(requested, actual),
            label + ": driver " + dimension.FullName + " state " + state + " status " + status +
            ", requested " + requested + ", read back " + actual);
    }

}
