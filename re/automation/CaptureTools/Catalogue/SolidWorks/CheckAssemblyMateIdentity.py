# SPDX-License-Identifier: MIT

def CheckAssemblyMateIdentity(case, observed, reference):
    expected={reference(case["prerequisites"],case["parameters"][name]) for name in ("first_component","second_component")}
    if len(expected)!=2:
        raise ValueError("mate fixture requires distinct pinned sources")
    identity=observed["assembly_mate_identity"]
    def Check(reading):
        if reading.get("status")!="observed" or reading.get("native_to_archive_correspondence")!="not_established":
            raise ValueError("mate identity held")
        mates=reading["mates"]
        if len(mates)!=1 or mates[0].get("status")!="observed" or mates[0].get("mate_type")!=3 or mates[0].get("endpoint_count")!=2:
            raise ValueError("expected one two-face parallel mate")
        ends=mates[0]["endpoints"]
        if len(ends)!=2 or {row.get("index") for row in ends}!={0,1} or {row.get("component_source_sha256") for row in ends}!=expected:
            raise ValueError("mate endpoint sources differ")
        for row in ends:
            if row.get("status")!="observed" or row.get("fixture_expected_cap") is not True or not row.get("configuration") or not row.get("feature_name") or not row.get("feature_type"):
                raise ValueError("mate endpoint is not the selected cap")
            if row.get("face_numeric_identity",{}).get("status")!="observed" or any(row.get(key,{}).get("status")!="observed" for key in ("component_reference","face_reference","feature_reference")):
                raise ValueError("mate endpoint identity unavailable")
    for key in ("baseline","fresh_reopen","unchanged_rebuild"):
        Check(identity[key])
    edits=identity["edits"]
    expected_edits=[e["parameter"] for e in case["options"]["program"]["edits"]]
    if [e["parameter"] for e in edits]!=expected_edits:
        raise ValueError("mate edit roster differs")
    for edit in edits:
        Check(edit["edited"]); Check(edit["restored"])
    reopened=identity["reopened_files"]
    if set(reopened)!=set(observed["reopened_files"]):
        raise ValueError("mate reopen roster differs")
    for reading in reopened.values():
        Check(reading)
