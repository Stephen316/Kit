# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import time
import sqlite3

from FusionRestartPairs import excludes_claim, installed as fusion_reservations
from FusionColdStartAdmission import (
    excludes_claim as excludes_cold_claim,
    installed as cold_reservations,
)
from SolidWorksBatchAdmission import ClaimExclusion, IsAdmissionInstalled
from HeldCaptureFence import Installed as HeldCaptureFenceInstalled, CheckBacking as CheckHeldCaptureBacking
from SolidworksCatalogueChunk import claim_jobs
from SharedQueue.Ranking import rank_order
from SharedQueue.Dispatch import dispatch_query, install_dispatch
from SharedQueue.State import installed as shared_installed
from Operations.CaptureGuard.ClaimVariantHolds import ClaimVariantHolds


# Version checks keep old controller stores on their original claim path.
def enabled(ledger):
    row = ledger.db.execute(
        "SELECT value FROM settings WHERE key='priority_schedule_version'"
    ).fetchone()
    if row is None:
        return False
    if row[0] != 1:
        raise ValueError("unsupported priority schedule extension")
    return True


# Both claim paths must use the same job ranking and resource admission.
def runnable_jobs(ledger, pool, *, grouped=False):
    where = """
        WHERE j.state='queued' AND j.next_run<=:now
        AND NOT EXISTS (
            SELECT 1 FROM job_resources r LEFT JOIN resources a ON a.name=r.resource
            WHERE r.job_id=j.id AND (COALESCE(a.available,0)=0 OR (
                SELECT COUNT(*) FROM job_resources held JOIN jobs owner ON owner.id=held.job_id
                WHERE held.resource=r.resource AND owner.state='running'
            )>=a.capacity)
        )
    """
    membership = (
        ""
        if pool is None
        else " AND j.kind IN (SELECT kind FROM pool_kinds WHERE pool=:pool) "
    )
    reservations = [
        predicate
        for active, predicate in (
            (fusion_reservations(ledger), excludes_claim),
            (cold_reservations(ledger), excludes_cold_claim),
            (IsAdmissionInstalled(ledger), ClaimExclusion),
        )
        if active
    ]
    where += "".join(f" AND NOT {predicate('j')} " for predicate in reservations)
    grid_reservation = "".join(
        f" AND NOT {predicate('grid')} " for predicate in reservations
    )
    params = {"now": time.time(), "pool": pool, "scope": pool or ""}
    variant_holds=ClaimVariantHolds(ledger)
    if variant_holds is not None:
        if variant_holds['blocked']:
            where += " AND j.kind<>'capture.catalogue.solidworks.batch' "
            grid_reservation += " AND grid.kind<>'capture.catalogue.solidworks.batch' "
        else:
            import json
            params['variant_held_jobs']=json.dumps(variant_holds['held'])
            where += " AND (j.kind<>'capture.catalogue.solidworks.batch' OR j.id NOT IN (SELECT value FROM json_each(:variant_held_jobs))) "
            grid_reservation += " AND (grid.kind<>'capture.catalogue.solidworks.batch' OR grid.id NOT IN (SELECT value FROM json_each(:variant_held_jobs))) "
    if HeldCaptureFenceInstalled(ledger):
        try:
            CheckHeldCaptureBacking(ledger)
            valid_fence = True
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error):
            valid_fence = False
        for alias, target in (('j', 'where'), ('grid', 'grid')):
            predicate = (f" AND ({alias}.kind<>'capture.catalogue.solidworks.batch' OR "
                         f"({alias}.id IN (SELECT job_id FROM held_capture_jobs) AND NOT EXISTS "
                         f"(SELECT 1 FROM attempts fence_attempt WHERE fence_attempt.job_id={alias}.id))) "
                         if valid_fence else f" AND {alias}.kind<>'capture.catalogue.solidworks.batch' ")
            if target == 'where':
                where += predicate
            else:
                grid_reservation += predicate
    allowed = claim_jobs(ledger.objects.root)
    if allowed is not None:
        where += " AND j.id IN (SELECT value FROM json_each(:catalogue_chunk_jobs)) "
        grid_reservation += " AND grid.id IN (SELECT value FROM json_each(:catalogue_chunk_jobs)) "
        params["catalogue_chunk_jobs"] = allowed
    limit = "" if grouped else " LIMIT 1"
    if not enabled(ledger):
        source, extra, order = "jobs j ", membership, "j.created,j.id"
        if shared_installed(ledger):
            install_dispatch(ledger)
            source, extra, order = dispatch_query(pool)
        return ledger.db.execute(
            "SELECT j.*, NULL AS schedule_lane, NULL AS schedule_family, NULL AS schedule_installation FROM "
            + source
            + where
            + extra
            + " ORDER BY "
            + order
            + limit,
            params,
        )
    return ledger.db.execute(
        """
        SELECT j.*, COALESCE(p.lane,1) AS schedule_lane,
               COALESCE(p.family,'') AS schedule_family, p.installation AS schedule_installation
        FROM jobs j
        LEFT JOIN a07_priority p ON p.job_id=j.id AND p.definition_hash=j.definition_hash
        LEFT JOIN a07_turns turn ON turn.pool=:scope
            AND turn.lane=COALESCE(p.lane,1) AND turn.family=COALESCE(p.family,'')
        """
        + where
        + membership
        + f"""
        AND (p.installation IS NULL OR EXISTS (
            SELECT 1 FROM resources i WHERE i.name=p.installation AND i.capacity=1
        ))
        AND (p.lane IS NULL OR p.lane<>2 OR NOT EXISTS (
            SELECT 1 FROM a07_priority request JOIN jobs grid ON grid.id=request.job_id
            WHERE request.installation=p.installation AND request.lane=0
              AND request.definition_hash=grid.definition_hash
              AND grid.state='queued'
              AND grid.next_run<=:now
              {grid_reservation}
              AND NOT EXISTS (
                  SELECT 1 FROM job_resources required
                  LEFT JOIN resources available ON available.name=required.resource
                  WHERE required.job_id=grid.id AND (COALESCE(available.available,0)=0 OR (
                      SELECT COUNT(*) FROM job_resources held
                      JOIN jobs owner ON owner.id=held.job_id
                      WHERE held.resource=required.resource AND owner.state='running'
                  )>=available.capacity)
              )
        ))
        ORDER BY schedule_lane,COALESCE(turn.attempt,0),
            {rank_order(ledger)}
            CASE WHEN p.job_id IS NOT NULL THEN (
                SELECT COUNT(*) FROM dependencies d JOIN jobs child ON child.id=d.job_id
                WHERE d.dependency=j.id AND child.state IN ('queued','waiting_evidence','waiting_ci','waiting_application')
            ) ELSE 0 END DESC,
            COALESCE(json_array_length(p.documents),0) DESC,
            COALESCE(json_array_length(p.evidence),0) DESC,
            j.created,j.id
        """
        + limit,
        params,
    )


# Advancing a family only on committed claims keeps rolls and restarts deterministic.
def record_turn(ledger, row, pool, attempt):
    if row["schedule_lane"] is None:
        return
    ledger.db.execute(
        "INSERT INTO a07_turns(pool,lane,family,attempt) VALUES (?,?,?,?) "
        "ON CONFLICT(pool,lane,family) DO UPDATE SET attempt=excluded.attempt",
        (pool or "", row["schedule_lane"], row["schedule_family"], attempt),
    )
