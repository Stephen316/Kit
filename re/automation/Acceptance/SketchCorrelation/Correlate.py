from collections import Counter


def correlate(native, sketches):
    counts = Counter(sketches=len(sketches))
    archive_domains = []
    for sketch in sketches:
        if sketch["class"] != "sgSketch":
            raise ValueError("unexpected archive sketch class")
        fields = sketch["fields"]
        points = fields["points"]
        lines = fields["lines"]
        point_pairs = [(row["point"]["f08"], row["point"]["f0c"]) for row in points]
        line_pairs = [(row["line"]["f08"], row["line"]["f0c"]) for row in lines]
        counts["points"] += len(points)
        counts["lines"] += len(lines)
        counts["nonzero_point_subtypes"] += sum(row["kind"] != 0 for row in points)
        counts["nonzero_line_flags"] += sum(row["flags"] != 0 for row in lines)
        counts["nonpositive_line_permanent_id"] += sum(row["line"]["f08"] <= 0 for row in lines)
        counts["nonpositive_line_creation_id"] += sum(row["line"]["f0c"] <= 0 for row in lines)
        counts["line_fd0_outside_ordinary_signature"] += sum(row["line"]["fd0"] != 1 for row in lines)
        counts["duplicate_point_member_pairs"] += len(point_pairs) - len(set(point_pairs))
        counts["duplicate_line_member_pairs"] += len(line_pairs) - len(set(line_pairs))
        counts["point_distance_nodes"] += len(fields["dims"]["val_g2"])
        counts["logical_one_operand_rows"] += len(fields["dims"]["log_g1"])
        counts["logical_two_operand_rows"] += len(fields["dims"]["log_g2"])
        counts["region_nodes"] += len(fields["f5d8"]["fields"]["items"])
        archive_domains.append((set(point_pairs), set(line_pairs)))
    candidates = []
    for sketch in native["sketches"].values():
        point_pairs = {tuple(key[-2:]) for key in sketch["points"]}
        line_pairs = {tuple(row[0][-2:]) for row in sketch["segments"]}
        candidates.append(sum(bool(point_pairs or line_pairs) and point_pairs == points and line_pairs == lines for points, lines in archive_domains))
    return {"counts": dict(sorted(counts.items())),
            "native_sketches_with_unique_member_pair_candidate": sum(count == 1 for count in candidates),
            "native_sketches_without_member_pair_candidate": sum(count == 0 for count in candidates),
            "native_sketches_with_ambiguous_member_pair_candidates": sum(count > 1 for count in candidates),
            "candidate_basis": "stored point and line f08/f0c pairs only; no coordinate or list-position correspondence",
            "confidence": "not found", "qualified_links": 0,
            "missing_authority": "exact-build native GetID getters to serialized member domains and owning sketch binding"}
