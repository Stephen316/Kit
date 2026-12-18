# Sheet conversion interface version

A complete catalogue capture build may be expected to compile against each supported installed SOLIDWORKS interop. The locally installed 33.0 and 31.2 assemblies do not expose `IConvertSolidFeatureData`, while 34.4 does. Resolve the interface from the selected interop at runtime and hold sheet conversion when it is absent; the remaining catalogue can still compile. Reflection against an actual native conversion remains unverified.
