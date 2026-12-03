from dataclasses import dataclass as MakeDataClass
from hashlib import sha256 as HashBytes


# preparation and native measurement must retain the same immutable output bytes
@MakeDataClass(frozen=True, slots=True)
class SpanCandidate:
    Payload: bytes

    # the measurement digest is derived from the exact payload handed to the caller
    @property
    def Digest(self) -> str:
        return HashBytes(self.Payload).hexdigest()
