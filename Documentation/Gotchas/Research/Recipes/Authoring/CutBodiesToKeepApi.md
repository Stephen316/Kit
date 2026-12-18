# Cut bodies-to-keep api

A caller might expect `IFeatureManager.FeatureCut4` to express the same bodies-to-keep choice offered by the cut dialog after a cut creates multiple bodies. The [native API documentation](https://help.solidworks.com/2024/english/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.ifeaturemanager~featurecut4.html) says that choice is unavailable through this method.

Keep the written cut-dialog recipe held until an independently verified API path can create and reopen the same feature semantics. Adding a separate delete/keep feature may produce the same final solid but changes the requested feature history and is not equivalent evidence.
