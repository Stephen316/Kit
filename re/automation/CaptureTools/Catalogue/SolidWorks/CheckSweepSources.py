# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

def CheckSweepSources(native):
    roles=(("profile",1),("path",4))
    for role,mark in roles:
        matches=native[role+"_equalities"]
        rows=[matches] if role=="profile" else matches
        if not isinstance(rows,list) or len(rows)!=1 or not SameSource(rows[0]):
            raise ValueError(f"sweep {role} source identity differs")
    if not any(key in native for key in ("profile_checks","path_checks")):
        return
    groups=[native.get(role+"_checks") for role,_ in roles]
    if any(not isinstance(group,list) or len(group)!=1 or not isinstance(group[0],dict) for group in groups):
        raise ValueError("sweep source evidence incomplete")
    if all("segments" in group[0] and "curves" in group[0] and not
           {"definition","marked","definition_equalities","marked_equalities","identity_source","mark"}.intersection(group[0])
           for group in groups):
        for (role,_),group in zip(roles,groups):
            row=native["profile_equalities"] if role=="profile" else native["path_equalities"][0]
            if len(row)!=3 or row[2]!=SegmentComparison(group[0],role):
                raise ValueError(f"sweep {role} segment summary differs")
        return
    owners=set()
    for (role,mark),group in zip(roles,groups):
        check=group[0]
        if type(check.get("mark")) is not int or check["mark"]!=mark or check.get("identity_source")!="definition":
            raise ValueError(f"sweep {role} attribution differs")
        for channel in ("definition","marked"):
            rows=check.get(channel+"_equalities")
            evidence=check.get(channel)
            if (not isinstance(rows,list) or len(rows)!=1 or not SameSource(rows[0])
                    or not isinstance(evidence,list) or len(evidence)!=1 or not isinstance(evidence[0],dict)):
                raise ValueError(f"sweep {role} {channel} source differs")
            item=evidence[0]
            if (type(item.get("expected_feature_id")) is not int or "source_feature_id" not in item
                    or item["expected_feature_id"]!=check["definition"][0]["expected_feature_id"]):
                raise ValueError(f"sweep {role} expected feature differs")
            raw=[item.get("feature_equality"),item.get("sketch_equality")]
            raw.append(SegmentComparison(item,role))
            owner=item.get("source_feature_id")
            if owner is not None and (type(owner) is not int or type(item.get("expected_feature_id")) is not int
                                      or owner!=item["expected_feature_id"]):
                raise ValueError(f"sweep {role} feature owner differs")
            encoded=raw if owner is None else raw[:2]+[1]+raw[2:]
            if not SameSource(raw) or rows[0]!=encoded:
                raise ValueError(f"sweep {role} raw identity differs")
        owners.add(check["definition"][0]["expected_feature_id"])
        expected=native["profile_equalities"] if role=="profile" else native["path_equalities"][0]
        if check["definition_equalities"][0]!=expected:
            raise ValueError(f"sweep {role} definition summary differs")
    if len(owners)!=2:
        raise ValueError("sweep profile and path share an owner")


def SameSource(row):
    return isinstance(row,list) and all(type(value) is int for value in row) and 1 in row


def SegmentComparison(item,role):
    segments=item.get("segments")
    curves=item.get("curves")
    if not isinstance(segments,list) or not isinstance(curves,list) or len(segments)!=1 or len(curves)!=1:
        raise ValueError(f"sweep {role} comparisons incomplete")
    segment,curve=segments[0],curves[0]
    if type(segment) is not int or (curve is None)!=(segment==1) or (curve is not None and type(curve) is not int):
        raise ValueError(f"sweep {role} segment or curve evidence differs")
    return segment if curve is None else curve
