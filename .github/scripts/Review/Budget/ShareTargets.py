# identical immutable target snapshots can share before bytes without losing reviewed source context
def ShareTargets(Sources: list[dict[str, object]]) -> list[dict[str, object]]:
    return [
        (
            {**Source, "target": None, "target_matches_before": True}
            if isinstance(Source.get("target"), str)
            and Source["target"] == Source.get("before")
            else dict(Source)
        )
        for Source in Sources
    ]
