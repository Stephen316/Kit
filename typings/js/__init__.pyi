class ArrayBuffer:
    def to_bytes(self) -> bytes: ...

class Uint8Array:
    @staticmethod
    def new(value: object) -> Uint8Array: ...
    def to_bytes(self) -> bytes: ...

class Object:
    @staticmethod
    def fromEntries(entries: object) -> object: ...

class CryptoKey: ...

class SubtleCrypto:
    async def importKey(
        self,
        format: str,
        keyData: Uint8Array,
        algorithm: object,
        extractable: bool,
        keyUsages: object,
    ) -> CryptoKey: ...
    async def sign(
        self, algorithm: object, key: CryptoKey, data: Uint8Array
    ) -> ArrayBuffer: ...

class Crypto:
    subtle: SubtleCrypto

crypto: Crypto

class ReadableStreamReadResult:
    done: bool
    value: Uint8Array

class ReadableStreamDefaultReader:
    async def read(self) -> ReadableStreamReadResult: ...
    async def cancel(self) -> None: ...
    def releaseLock(self) -> None: ...

class ReadableStream:
    def getReader(self) -> ReadableStreamDefaultReader: ...

class Request:
    url: str
    method: str
    headers: Headers

class Headers:
    def get(self, name: str) -> str | None: ...
