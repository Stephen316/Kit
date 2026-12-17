# Scheduling document prerequisites

The existing capture owner can call `NextDocumentBatch(documents, reports, limit=...)` from `CaptureTools.Catalogue.SolidWorks.DocumentStages`. Give it the unresolved input cases for the whole request and the same revision's complete, verified RunSolidBatch report history, including rejections. Do not mix histories or omit failed attempts. The caller owns evidence admission, budget, source revision checks and the capture lease.

A ready result supplies `cases` and a `sources` mapping for the existing PrerequisiteFiles argument. Schedule only that batch under the usual controls. Record outcomes before replanning. Rejected cases stay held, including documents that depend on them. Drained means the supplied history covers all requested cases. It does not establish CAD acceptance.

Only the assembly and drawing demonstrators with reproducible default part prerequisites are supported. Each prerequisite uses the earlier verified baseline-a save. The planner checks its receipt and digest. Preparation rechecks that digest before copying. The planner compares completed documents with the selected prerequisite pins. No worker starts automatically from this function.

CheckDocumentContract.py used synthetic inputs to plan three shared parts and then two documents. Both batches passed installed interop compile-only validation. The process check covered order independence, a one-case limit, restart from partial results, selective rejection, exhausted holds, duplicate history, wrong configured inputs, stale pins and invalid modes. No native capture or vendor verification was performed.
