from dataclasses import dataclass as MakeDataClass


# custody isolates process facts from observations so their recorded identity cannot be inferred
@MakeDataClass(frozen=True, slots=True)
class StageData:
    JobId: str
    BirthFiletime: int
    SubmittedNs: int
    CompletedNs: int
    Observations: dict[str, object]
