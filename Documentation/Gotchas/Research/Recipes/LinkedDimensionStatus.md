# Linked dimension status

A caller might assume a zero return code means that linking dimensions succeeded. SOLIDWORKS documents `swLinkDimensionError_NoError` as **1**, while zero represents an unknown error. See [the native status enumeration](https://help.solidworks.com/2024/english/api/swconst/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swLinkDimensionError_e.html) and [SetLinkedText](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IDisplayDimension~SetLinkedText.html).

Check for 1 and independently read both dimensions' shared names and driving values after reopening. Do not equate an equation or equal geometry with a native shared-value link.
