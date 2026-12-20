using System;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Runtime.Serialization;
public static class SweepInterfaces {
 public static object Owner, Curve, Segment, Data, Selection, Profile, PathFeature, DefinitionProfile, DefinitionPath, MarkedProfile, MarkedPath;
 public static int Count=1, MarkedCount=1;
 public static int Same(object a,object b){return Object.ReferenceEquals(a,b)?1:0;}
 public static int Id(object o){return ReferenceEquals(o,PathFeature)?2:1;}
 public static object Marked(int mark){return mark==1?MarkedProfile:MarkedPath;}
 public static object Segments(){return Enumerable.Repeat(Segment,Count).ToArray();}
 public static object Make(params Type[] interfaces) {
  var ab=AppDomain.CurrentDomain.DefineDynamicAssembly(new AssemblyName("D"+Guid.NewGuid().ToString("N")),AssemblyBuilderAccess.Run);
  var tb=ab.DefineDynamicModule("M").DefineType("D",TypeAttributes.Public|TypeAttributes.Class);
  foreach(var t in interfaces) tb.AddInterfaceImplementation(t);
  int ix=0;
  foreach(var t in interfaces.Concat(interfaces.SelectMany(i=>i.GetInterfaces())).Distinct()) foreach(var m in t.GetMethods()) {
   var ps=m.GetParameters(); var mb=tb.DefineMethod("Impl"+(ix++),MethodAttributes.Public|MethodAttributes.Virtual|MethodAttributes.Final|MethodAttributes.NewSlot,m.ReturnType,ps.Select(x=>x.ParameterType).ToArray());
   var il=mb.GetILGenerator();
   switch(m.Name) {
    case "ClearSelection2": break;
    case "get_SelectionManager": il.Emit(OpCodes.Ldsfld,typeof(SweepInterfaces).GetField("Selection")); break;
    case "GetDefinition": il.Emit(OpCodes.Ldsfld,typeof(SweepInterfaces).GetField("Data")); break;
    case "AccessSelections": il.Emit(OpCodes.Ldc_I4_1); break;
    case "ReleaseSelectionAccess": break;
    case "get_Profile": il.Emit(OpCodes.Ldsfld,typeof(SweepInterfaces).GetField("DefinitionProfile")); break;
    case "get_Path": il.Emit(OpCodes.Ldsfld,typeof(SweepInterfaces).GetField("DefinitionPath")); break;
    case "GetSelectedObjectCount2": il.Emit(OpCodes.Ldsfld,typeof(SweepInterfaces).GetField("MarkedCount")); break;
    case "GetSelectedObject6": il.Emit(OpCodes.Ldarg_2); il.Emit(OpCodes.Call,typeof(SweepInterfaces).GetMethod("Marked")); break;
    case "get_CircularProfile": il.Emit(OpCodes.Ldc_I4_0); break;
    case "get_TwistControlType": il.Emit(OpCodes.Ldc_I4_0); break;
    case "GetTwistAngle": il.Emit(OpCodes.Ldc_R8,0.0); break;
    case "IsSame": il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Call,typeof(SweepInterfaces).GetMethod("Same"));break;
    case "GetSketchSegments": il.Emit(OpCodes.Call,typeof(SweepInterfaces).GetMethod("Segments"));break;
    case "GetSpecificFeature2":
    case "GetSketch": il.Emit(OpCodes.Ldsfld,typeof(SweepInterfaces).GetField("Owner")); il.Emit(OpCodes.Castclass,m.ReturnType); break;
    case "GetCurve": if(t.Name=="IEdge"){il.Emit(OpCodes.Ldnull);break;} il.Emit(OpCodes.Ldsfld,typeof(SweepInterfaces).GetField("Curve")); break;
    case "GetID": if(m.ReturnType==typeof(object)){il.Emit(OpCodes.Ldc_I4_1);il.Emit(OpCodes.Box,typeof(int));} else {il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Call,typeof(SweepInterfaces).GetMethod("Id"));} break;
    default: il.Emit(OpCodes.Ldstr,t.Name+"."+m.Name); il.Emit(OpCodes.Newobj,typeof(NotSupportedException).GetConstructor(new[]{typeof(string)})); il.Emit(OpCodes.Throw); tb.DefineMethodOverride(mb,m); continue;
   }
   il.Emit(OpCodes.Ret); tb.DefineMethodOverride(mb,m);
  }
  return Activator.CreateInstance(tb.CreateType());
 }
 public static object Capture(Type t) { return FormatterServices.GetUninitializedObject(t); }
}
