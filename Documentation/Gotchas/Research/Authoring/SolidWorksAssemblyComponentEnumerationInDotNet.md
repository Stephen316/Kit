# Assembly component enumeration from .NET

`IAssemblyDoc.IGetComponents` looks like an array-returning alternative to
`GetComponents`, but SOLIDWORKS documents it as unsupported in C# and other
.NET languages. It is intended for in-process unmanaged C++.

Use `IAssemblyDoc.GetComponents` for C# readback. Its returned components can
be in any order, so do not treat their order as assembly hierarchy or stable
identity. This is an API documentation finding, not a native measurement.
See [IGetComponents](https://help.solidworks.com/2026/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IAssemblyDoc~IGetComponents.html)
and [GetComponents](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IAssemblyDoc~GetComponents.html).
