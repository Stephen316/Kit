# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS={"move-face":"dce1f4518c399cd0e1d24623288b99fc9a5b3253cebd261c5a3ba8b264a92caf",
      "offset-face":"89c1e8588057e031ca8309e767b52bd026f4c4fa7a5ccfc929b0dc8361d71394"}
KFaceEditBuilders={name:{"applications":("solidworks",),"modes":("qualification",),"profile":"face_seed",
    "operation":"face_edit","extent":"none","effect":"adds","seed":"block",
    "defaults":{("dx_mm" if name=="move-face" else "distance_mm"):(5 if name=="move-face" else 2)},
    "units":{("dx_mm" if name=="move-face" else "distance_mm"):"mm"},
    "domains":{("dx_mm" if name=="move-face" else "distance_mm"):(1.0,10.0)},
    "native_fields":{("dx_mm" if name=="move-face" else "distance_mm"):("RecipeFeature","face.distance")},
    "basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":(),
    "written_edit":(("dx_mm",8) if name=="move-face" else ("distance_mm",3)),"written_recipe_sha256":pin} for name,pin in PINS.items()}

KFaceEditBuilders.update({name:{"applications":("solidworks",),"modes":("qualification",),"profile":"face_seed",
    "operation":"face_delete","extent":"none","effect":"removes" if name=="delete-face" else "keeps","seed":"block",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,"written_recipe_sha256":pin}
    for name,pin in {"delete-face":"5e7d6f279876b6804d0d0443a28eeb8fc4572e8a5f139a701989c76c6ba7d981",
    "delete-fill-face":"21089425e9b1c5779c2924592d9517381d646ad85fab9d144cef0d46d0ab757a",
    "delete-patch-face":"3399e14860b56645977bef4cc8c90594c64ec07ea171d41f97d96f16b3c0b2e5"}.items()})

KFaceEditBuilders["rotate-face"]={"applications":("solidworks",),"modes":("qualification",),"profile":"face_seed",
    "operation":"face_edit","extent":"none","effect":"adds","seed":"block","defaults":{},"units":{},"domains":{},
    "native_fields":{},"basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"5c23edd0cea753a64f92f2ba92ce6d536b9ad5c8124fa497ab7dc26b25e03fe8"}

KFaceEditBuilders["sketch-on-face"]={"applications":("solidworks",),"modes":("qualification",),"profile":"face_seed",
    "operation":"face_sketch","extent":"none","effect":"keeps","seed":"block",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"652bdc37f57560b2ba42934462c22b355b2f4bf91ad5d17be39e94a6fd619719"}

KFaceEditBuilders["ref-com"]={"applications":("solidworks",),"modes":("qualification",),"profile":"face_seed",
    "operation":"center_of_mass_reference","extent":"none","effect":"keeps","seed":"block",
    "defaults":{"seed_width_mm":40},"units":{"seed_width_mm":"mm"},"domains":{"seed_width_mm":(40.0,60.0)},
    "native_fields":{"seed_width_mm":("SeedProfile","profile.width_mm")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":("seed_width_mm",60),
    "written_recipe_sha256":"97589acc23cb0027c081b9d6741f59c2f72d0afcf8abe2c5e8b3d73c24bbdbe7"}

KFaceEditBuilders["sk-convert"]={"applications":("solidworks",),"modes":("qualification",),"profile":"face_seed",
    "operation":"convert_face_edges","extent":"none","effect":"keeps","seed":"block",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"39a9136f3472acc109b6865492c720d0d11b42c43da74000b29fb7cfc1c21e39"}

KFaceEditBuilders["surface-planar"]={"applications":("solidworks",),"modes":("qualification",),"profile":"surface_rectangle",
    "operation":"planar_surface","extent":"none","effect":"none","seed":None,
    "defaults":{"width_mm":40},"units":{"width_mm":"mm"},"domains":{"width_mm":(40.0,50.0)},
    "native_fields":{"width_mm":("SurfaceProfile","profile.width_mm")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":("width_mm",50),
    "written_recipe_sha256":"ec269ff47bb0db2f6e41b4b7005aaa0a7a3900ca3c28d8e56b75ecfd7ad3fe3e"}

KFaceEditBuilders["surface-offset"]={"applications":("solidworks",),"modes":("qualification",),"profile":"surface_rectangle",
    "operation":"offset_surface","extent":"none","effect":"none","seed":"surface",
    "defaults":{"distance_mm":5},"units":{"distance_mm":"mm"},"domains":{"distance_mm":(5.0,8.0)},
    "native_fields":{"distance_mm":("OffsetSurfaceFeature","surface.distance")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":("distance_mm",8),
    "written_recipe_sha256":"435940b3922c4fd6e924241d39cf7c3146229f317834fca32e4448cfbc2fbbc6"}

KFaceEditBuilders["surface-extend"]={"applications":("solidworks",),"modes":("qualification",),"profile":"surface_rectangle",
    "operation":"extend_surface","extent":"none","effect":"none","seed":"surface",
    "defaults":{"distance_mm":10},"units":{"distance_mm":"mm"},"domains":{"distance_mm":(10.0,20.0)},
    "native_fields":{"distance_mm":("ExtendSurfaceFeature","surface.distance")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":("Linear extension.",),"written_edit":("distance_mm",20),
    "written_recipe_sha256":"eb7c7e67af2e4e8d1e014c944698721496f0faf0965a9256699320d20048cd42"}

KFaceEditBuilders["thicken"]={"applications":("solidworks",),"modes":("qualification",),"profile":"surface_rectangle",
    "operation":"thicken_surface","extent":"none","effect":"none","seed":"surface",
    "defaults":{"thickness_mm":2},"units":{"thickness_mm":"mm"},"domains":{"thickness_mm":(2.0,3.0)},
    "native_fields":{"thickness_mm":("ThickenFeature","surface.thickness")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":("Both sides.",),"written_edit":("thickness_mm",3),
    "written_recipe_sha256":"c161cbde6f9d65d0174863b9fde679ecc3d15f945ca7b450c31299b1ddceca5c"}

KFaceEditBuilders["extrude-surface"]={"applications":("solidworks",),"modes":("qualification",),"profile":"surface_line",
    "operation":"extrude_surface","extent":"none","effect":"none","seed":None,
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":("Capped end.",),"written_edit":None,
    "written_recipe_sha256":"9cd7fbe98369ebd0a8635b226509a0d11fdb386eee11ed1628b7493d0962d020"}

KFaceEditBuilders["revolve-surface"]={"applications":("solidworks",),"modes":("qualification",),"profile":"surface_line",
    "operation":"revolve_surface","extent":"none","effect":"none","seed":None,
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"60fcafbc291baaf34831b1e5985ebdbf4ea3406f36e8fec228182c382c0edbb5"}

KFaceEditBuilders["sweep-boss"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sweep_circle",
    "operation":"boss_sweep","extent":"none","effect":"none","seed":None,
    "defaults":{"diameter_mm":4},"units":{"diameter_mm":"mm"},"domains":{"diameter_mm":(4.0,6.0)},
    "native_fields":{"diameter_mm":("SweepProfile","profile.diameter_mm")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":("Twist 90 degrees along the path.","Path with a tangent arc."),"written_edit":("diameter_mm",6),
    "written_recipe_sha256":"becffd3a316eafaa330c0886a98d9dcf2c9c0e356ecaaf2c8903e154bf74dc67"}

KFaceEditBuilders["sweep-surface"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sweep_lines",
    "operation":"surface_sweep","extent":"none","effect":"none","seed":None,
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"817cf952d9b4382e266928e9d3be6a4a435bea58bcdada565306fb5f33fba799"}

KFaceEditBuilders["sweep-thin"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sweep_lines",
    "operation":"thin_sweep","extent":"none","effect":"none","seed":None,
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"c9165b5edc9467422c578af1af3d3de21587fadeb4dff13a8d7e45400c712d18"}

KFaceEditBuilders["sweep-cut"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sweep_circle",
    "operation":"cut_sweep","extent":"none","effect":"removes","seed":"block",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"e6907e69d421713f78b3e9069dfd3868c31c4748b5f13d0c70b1bacbcdc49a89"}
