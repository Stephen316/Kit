# only independently qualified exact native receipts can authorize publication
KSpanSeals: frozenset[str] = frozenset(
    {
        "a50193e54e29e9f73b6f78738495b34ab6573afaa9a298b128d34ef6a064819c",
        "5360a602c4ab213de75b401acf28881512d1814a08a07ed5664721bd43f92b8b",
    }
)


# manifest digests bind captured data but require independent qualification before publication
def CheckSpanSeal(ReceiptDigest: str) -> None:
    if ReceiptDigest not in KSpanSeals:
        raise ValueError(
            "Fusion span receipt lacks independent publication qualification"
        )
