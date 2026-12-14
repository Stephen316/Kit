# Resident reader serializes claims

Increasing inference claim count does not create independent decoder execution when all claims use one resident request endpoint. That endpoint serves requests serially. Parallel catalogue execution uses distinct owned decoder worker processes and aggregate process-group memory admission from the existing parallel-reader implementation.

Similarly, multiple repair executor threads cannot bypass a long snapshot-wide ledger lock. Provider work needs scope/rule ownership, while charge counting and publication share a short ledger lock. Native coordination is different: its single outer owner already launches multiple isolated desktop sessions and must keep its application resource lock.

The weighted process scenario records real worker identities and overlap. Worker ceilings and launcher receipts alone do not prove concurrency.
