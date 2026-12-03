# the two control observations bracket every independently launched candidate lifecycle
KSpanStages = (
    "ControlBefore",
    "Probe1Candidate",
    "Probe1ReopenEdited",
    "Probe1ReopenRestored",
    "Probe2Candidate",
    "Probe2ReopenEdited",
    "Probe2ReopenRestored",
    "ControlAfter",
)

# custody is deliberately limited to fixed names and never follows receipt paths
KSpanArtifacts: tuple[str, ...] = (
    ("Intake.json",)
    + tuple(
        f"{Stage}-{KindValue}.json"
        for Stage in KSpanStages
        for KindValue in ("NativeStage", "Dispatch", "Transport", "Task")
    )
    + (
        "ControlBefore.f3d",
        "Probe1Edited.f3d",
        "Probe1Restored.f3d",
        "Probe2Edited.f3d",
        "Probe2Restored.f3d",
        "ControlAfter.f3d",
    )
)
