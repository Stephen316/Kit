def compare(left, right):
    result = {"owner_label_sets_equal": set(left["sketches"]) == set(right["sketches"])}
    if not result["owner_label_sets_equal"]:
        return result
    for section in ("points", "segments", "relations", "contours", "regions", "unsupported_segments"):
        result[section + "_observations_equal"] = all(left["sketches"][owner][section] == right["sketches"][owner][section] for owner in left["sketches"])
    def ordered(value):
        import json
        return sorted(json.dumps(row, sort_keys=True) for row in value)
    def current(row):
        return {key: row[key] for key in ("type", "entity_types", "operands", "current_observation")}
    def definition(row):
        return {key: row[key] for key in ("type", "entity_types", "operands", "current_observation", "parameter", "definition_observation")}
    result["relation_type_ordered_operands_equal"] = all(
        ordered(map(current, left["sketches"][owner]["relations"])) == ordered(map(current, right["sketches"][owner]["relations"]))
        for owner in left["sketches"])
    left_relations = [row for sketch in left["sketches"].values() for row in sketch["relations"]]
    right_relations = [row for sketch in right["sketches"].values() for row in sketch["relations"]]
    definition_recorded = all(row["definition_observation"]["status"] != "not_recorded" for row in left_relations + right_relations)
    result["definition_observations_equal"] = (all(
        ordered(map(definition, left["sketches"][owner]["relations"])) == ordered(map(definition, right["sketches"][owner]["relations"]))
        for owner in left["sketches"]) if definition_recorded else None)
    result["features_observations_equal"] = left["features"] == right["features"]
    result["display_parameter_names_roles_equal"] = all(
        sorted((row["parameter"].get("status"), row["parameter"].get("name", ""), row["parameter"].get("driven_state", -1)) for row in left["sketches"][owner]["relations"])
        == sorted((row["parameter"].get("status"), row["parameter"].get("name", ""), row["parameter"].get("driven_state", -1)) for row in right["sketches"][owner]["relations"])
        for owner in left["sketches"])
    return result
