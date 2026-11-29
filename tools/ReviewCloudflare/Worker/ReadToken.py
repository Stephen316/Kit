from __future__ import annotations

from base64 import b64decode, urlsafe_b64encode
from json import dumps
from time import time
from typing import TYPE_CHECKING

from js import Object, Uint8Array, crypto
from pyodide.ffi import to_js
from workers import fetch

from ReadObject import ReadObject
from ReadRegistry import ReadRegistry

if TYPE_CHECKING:
    from WorkerTypes import ReviewSettings


# installation credentials must remain short lived and restricted to this repository
async def ReadToken(Settings: ReviewSettings) -> str:
    Registry = ReadRegistry(Settings)
    Header = urlsafe_b64encode(b'{"alg":"RS256","typ":"JWT"}').rstrip(b"=")
    Claims = urlsafe_b64encode(
        dumps(
            {
                "iat": int(time()) - 30,
                "exp": int(time()) + 300,
                "iss": Registry["AccountReview"]["AppId"],
            },
            separators=(",", ":"),
        ).encode()
    ).rstrip(b"=")
    Message = Header + b"." + Claims
    PrivateBytes = b64decode(
        "".join(
            EntryLine
            for EntryLine in str(Settings.REVIEW_APP_PRIVATE_KEY).splitlines()
            if not EntryLine.startswith("---")
        ),
        validate=True,
    )
    SigningKey = await crypto.subtle.importKey(
        "pkcs8",
        Uint8Array.new(to_js(list(PrivateBytes))),
        to_js(
            {"name": "RSASSA-PKCS1-v1_5", "hash": "SHA-256"},
            dict_converter=Object.fromEntries,
        ),
        False,
        to_js(["sign"]),
    )
    Signature = await crypto.subtle.sign(
        "RSASSA-PKCS1-v1_5", SigningKey, Uint8Array.new(to_js(list(Message)))
    )
    SignedToken = (
        Message + b"." + urlsafe_b64encode(Signature.to_bytes()).rstrip(b"=")
    ).decode()
    Result = await fetch(
        f"https://api.github.com/app/installations/{int(Settings.REVIEW_INSTALLATION_ID)}/access_tokens",
        method="POST",
        headers={
            "authorization": f"Bearer {SignedToken}",
            "accept": "application/vnd.github+json",
            "x-github-api-version": "2022-11-28",
            "user-agent": "AccountReviewer",
        },
        body=dumps(
            {
                "repository_ids": [int(Settings.REVIEW_REPOSITORY_ID)],
                "permissions": {
                    "actions": "write",
                    "contents": "read",
                    "issues": "write",
                    "pull_requests": "write",
                },
            }
        ),
        redirect="manual",
    )
    if Result.status != 201:
        raise RuntimeError("Installation authorization failed")
    Token = ReadObject(await Result.json())["token"]
    if not isinstance(Token, str) or len(Token) > 2048:
        raise ValueError("Invalid installation credential")
    return Token
