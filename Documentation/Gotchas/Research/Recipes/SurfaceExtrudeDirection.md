# Surface extrusion direction

Surface extrusion direction is relative to the sketch frame, which can be flipped against world +Z. The capture computes the frame orientation and requests the corresponding blind direction, then independently requires the reopened sheet to occupy z = 0 through z = 10 mm. Native direction behavior remains unverified. The [surface extrusion API](https://help.solidworks.com/2018/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~FeatureExtruRefSurface3.html) also uses `Sd = true` for a single-ended extrusion.
