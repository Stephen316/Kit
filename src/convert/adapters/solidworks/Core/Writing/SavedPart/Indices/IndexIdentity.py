from dataclasses import dataclass as DataClass


# saved index fields bind document presentation to the active native header
@DataClass(frozen=True, slots=True)
class IndexIdentity:
    Created: int
    Updated: int
    UpdateStamp: int
    PartPath: str
    ModelName: str
    DocName: str
    ConfigName: str
