# Investigator login home isolation

Expected: an authenticated investigator can use its existing local Codex login when a supervisor dispatches its worker.

Observed: the supervisor gives each runner a private working home and constructs a restricted environment. An investigator started in that session does not automatically inherit its operator's Codex login location.

Workaround: bind the local Codex login directory in the investigator pool's private operator admission. Only the trusted investigator worker applies that path when it starts the existing login transport. Keep credential bytes in the original login directory and keep the admission local. The shared ledger still owns all provider reservations. [Independent investigation pool](../../../../Changes/Research/Investigator/IndependentInvestigationPool.md)
