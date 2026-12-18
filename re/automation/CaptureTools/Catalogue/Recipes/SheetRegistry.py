# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

KSheetBuilders={"sm-base-flange":{"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_base","extent":"none","effect":"none","seed":None,
    "defaults":{"thickness_mm":1},"units":{"thickness_mm":"mm"},"domains":{"thickness_mm":(1.0,2.0)},
    "native_fields":{"thickness_mm":("RecipeFeature","sheet.thickness")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":("thickness_mm",2),
    "written_recipe_sha256":"0049551d57efc49770364e1cdd4a46aac6cd2975b65788507a474b43f62a9bb2"}}

KSheetBuilders["sm-parameters"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_parameters","extent":"none","effect":"keeps","seed":"sheet",
    "defaults":{"thickness_mm":1},"units":{"thickness_mm":"mm"},"domains":{"thickness_mm":(1.0,2.0)},
    "native_fields":{"thickness_mm":("RecipeSheetParameters","sheet.thickness")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":("thickness_mm",2),
    "written_recipe_sha256":"5c61dddb2a083dc59d0749969b3f15115435a6e0dcce1985002c976ac9b75111"}

KSheetBuilders["sm-tab"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_tab","extent":"none","effect":"adds","seed":"sheet",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"4b241c0f592d81645068daf3119db9ef19ad3536d2bb2e948392455dd3aee7d1"}

KSheetBuilders["sm-convert"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_convert","extent":"none","effect":"none","seed":None,
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"6dfe2b39da9e43ce1a7056812e12919a2c2a0497febf9c4300e7fcf5750f90b9"}

KSheetBuilders["sm-cross-break"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_cross_break","extent":"none","effect":"keeps","seed":"sheet",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"62cbdd7a39bedda7ea2d516304d8228f213a7b2d637707528d853fe0721f95ce"}

KSheetBuilders["sm-edge-flange"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_edge_flange","extent":"none","effect":"adds","seed":"sheet",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":("Length to inner virtual sharp.","Angle 60 degrees."),"written_edit":None,
    "written_recipe_sha256":"ef589b8dc8116088f7d9ee10466555a0e8249669aa22b5e45802d30b3918e893"}

KSheetBuilders["sm-flat-pattern"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_flat_pattern","extent":"none","effect":"none","seed":None,
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"dc236aff13c8e98e6fd816bd87df0d5f1fb1b5d155499b9a5bb7840fd2063a79"}

for name,pin in {"sm-flatten":"b4500a94862529f5c279991bb66351ff459bd3340911870b17fe31a3c6093a17",
                 "sm-bend-lines":"fa476f1d451dec50790714a74ab850c249166bd164acb6f861cd14e6de1039aa"}.items():
    KSheetBuilders[name]={**KSheetBuilders["sm-flat-pattern"],"written_recipe_sha256":pin}

KSheetBuilders["sm-flat-config"]={**KSheetBuilders["sm-flat-pattern"],"operation":"sheet_flat_config",
    "written_recipe_sha256":"1872f1c48cf936a5bbffccdc2c1c363d4d542673cf1bd654b28d312626e99abb"}

for name,pin in {"sm-unfold":"0728b7815baeb00c6765d2988942cccef94e0a670cb1aa4861402166eb282c3c",
                 "sm-fold":"ff656fd708afdfba43f06cc3f54e5e5c66efb956de05baf3a9b94a8862818c4b"}.items():
    KSheetBuilders[name]={**KSheetBuilders["sm-flat-pattern"],"operation":"sheet_fold_operation","written_recipe_sha256":pin}

KSheetBuilders["sm-break-corner"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_break_corner","extent":"none","effect":"removes","seed":"sheet",
    "defaults":{"distance_mm":5},"units":{"distance_mm":"mm"},"domains":{"distance_mm":(4.0,5.0)},
    "native_fields":{"distance_mm":("BreakCornerFeature","corner.distance")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":("Fillet break of radius 5 (volume 800 - 4*(25 - 25*pi/4)).",),"written_edit":("distance_mm",4),
    "written_recipe_sha256":"c2fbc3d64adb09c2f8e426923fe0d96f5b478554cf458288cd14fc21855fd2d5"}

KSheetBuilders["sm-sketched-bend"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_sketched_bend","extent":"none","effect":"adds","seed":"sheet",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"2308007bf2be0333daa8ba7d1f2ef23a47f789cfeed6632342030806de662874"}

KSheetBuilders["sm-jog"]={"applications":("solidworks",),"modes":("qualification",),"profile":"sheet_base",
    "operation":"sheet_jog","extent":"none","effect":"adds","seed":"sheet",
    "defaults":{},"units":{},"domains":{},"native_fields":{},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":(),"written_edit":None,
    "written_recipe_sha256":"bdcb6ed021934c7f193d2193867f4ee7c248ce9bd41624c79af96a7d7b53a2fb"}
