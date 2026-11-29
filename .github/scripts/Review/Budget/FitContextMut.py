import json as JsonTools

from Budget.CoverContextMut import CoverContextMut
from Budget.TrimPatches import TrimPatches
from Budget.ShareTargets import ShareTargets
from Input.ReadRelations import ReadRelations


# final metadata and generated receipts share the same bounded context as immutable source snapshots
def FitContextMut(
    Context: dict[str, object],
    Evidence: dict[str, object],
    Settings: dict[str, object],
    Sources: list[dict[str, object]],
) -> str:
    while True:
        Covered = [dict(Source) for Source in Sources]
        CoverContextMut(Context, Evidence, Settings, Covered)
        Context["related_context"] = ReadRelations([], Evidence, 0)
        Context["related_context"] = ReadRelations(
            Covered,
            Evidence,
            min(80000, max(0, 900000 - len(JsonTools.dumps(Context).encode()))),
        )
        Content = JsonTools.dumps(Context)
        if len(Content.encode()) <= 900000:
            return Content
        Trimmed = TrimPatches(Sources)
        if Trimmed != Sources:
            Sources[:] = Trimmed
            continue
        Shared = ShareTargets(Sources)
        if Shared != Sources:
            Sources[:] = Shared
            continue
        for Source in reversed(Sources):
            if any(
                isinstance(Source.get(Field), str)
                for Field in ("before", "after", "target")
            ):
                Source.update(
                    {
                        "before": None,
                        "after": None,
                        "target": None,
                        "patch": None,
                        "omitted": "Complete source exceeds the review context budget",
                    }
                )
                _ = Source.pop("target_matches_before", None)
                break
        else:
            raise ValueError("Review context exceeds the encoded input budget")
