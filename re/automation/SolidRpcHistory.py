from Artifacts import Artifacts
from ResourceOccupancy import closed_attempt_receipt, stored_record
from StoreRead import read_store
from CaptureTools.Catalogue.SolidWorks.SolidRecovery import RPC_LOST


def count_rpc_losses(adapter, claim):
    database = adapter.store / "ledger.sqlite3"
    if database.is_symlink() or not database.is_file():
        raise ValueError("RPC recovery requires an initialized controller store")
    objects = Artifacts(adapter.store, create=False)
    count = 0
    with read_store(database, adapter.owner, (4,)) as connection:
        attempts = connection.execute(
            "SELECT id,job_id,generation,number,fingerprint,started,ended,receipt "
            "FROM attempts WHERE job_id=? AND generation=? AND fingerprint=? "
            "AND number<? ORDER BY number",
            (claim["job"]["id"], claim["generation"], claim["fingerprint"], claim["attempt"]),
        ).fetchall()
        for attempt in attempts:
            receipt = closed_attempt_receipt(objects, attempt)
            checksum = receipt["result_sha256"]
            if checksum is None:
                continue
            result = stored_record(objects, checksum)
            observed = result.get("receipt", {})
            if (
                observed.get("kind") == claim["job"]["kind"]
                and observed.get("exit_status") == RPC_LOST
                and observed.get("signal") is None
                and observed.get("stop_reason") is None
            ):
                count += 1
    return count
