from dataclasses import dataclass as DataClass


# the part writer and sidecars share the emitted indices and their retained model owners
@DataClass(frozen=True, slots=True)
class SavedIndices:
    Members: dict[str, bytes]
    PartPath: str
    DepthOwner: tuple[str, int]
    BossOwner: tuple[str, int]
    ConfigName: str
