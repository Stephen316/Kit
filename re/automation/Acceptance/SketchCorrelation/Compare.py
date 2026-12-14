def compare(left, right):
    result = {"owner_label_sets_equal": set(left["sketches"]) == set(right["sketches"])}
    if not result["owner_label_sets_equal"]:
        return result
    for section in ("points", "segments", "relations", "contours", "regions", "unsupported_segments"):
        result[section + "_observations_equal"] = all(left["sketches"][owner][section] == right["sketches"][owner][section] for owner in left["sketches"])
    result["relation_type_ordered_operands_equal"] = all(
        sorted((row["type"], row["operands"]) for row in left["sketches"][owner]["relations"])
        == sorted((row["type"], row["operands"]) for row in right["sketches"][owner]["relations"])
        for owner in left["sketches"])
    result["features_observations_equal"] = left["features"] == right["features"]
    result["display_parameter_names_roles_equal"] = all(
        sorted((row["parameter"].get("status"), row["parameter"].get("name", ""), row["parameter"].get("driven_state", -1)) for row in left["sketches"][owner]["relations"])
        == sorted((row["parameter"].get("status"), row["parameter"].get("name", ""), row["parameter"].get("driven_state", -1)) for row in right["sketches"][owner]["relations"])
        for owner in left["sketches"])
    return result
