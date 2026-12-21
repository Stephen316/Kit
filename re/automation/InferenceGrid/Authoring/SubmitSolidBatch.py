# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
from CaptureTools.Catalogue.SolidWorks.SolidBatchSize import (
    KLegacySolidBatchCases,
    KSolidBatchCases,
    SolidBatchScale,
)
from InferenceGrid.Resume import BindGrid
from Ledger import Ledger
from InferenceGrid.Authoring.EditContrasts import RULE
from Records import digest, read_record
from InferenceGrid.Authoring.DocumentJobs import BindParents, Partition, Identity


# Blind studies share the worker contract but keep decode jobs outside the capture queue.
def BatchCapture(record, inputs_pin, revision, resource, attempts, edges):
    pin = digest(record)
    return {
        "tool_version": revision,
        "rule_version": "catalogue-recipe-builders@1",
        "id": "catalogue-capture-batch:" + digest([inputs_pin, pin]),
        "kind": "capture.catalogue.solidworks.batch",
        "inputs": {"cases": "catalogue-cases:" + pin, **edges},
        **({"depends_on": sorted({e["dependency"] for e in edges.values()})} if edges else {}),
        "resources": [resource],
        "options": {"cases_sha256": pin},
        "timeout_seconds": 3600 * SolidBatchScale(len(record["samples"])),
        "max_attempts": attempts,
    }


# a native batch amortizes process startup without sharing accepted bundles or decoder verdicts between cases
def SubmitBatch(Directory, PlanValue, Resource):
    Samples = [
        {
            "sample": Identity,
            "case": {
                NameValue: Value
                for NameValue, Value in Selection["case"].items()
                if NameValue != "id"
            },
        }
        for Identity, Selection in sorted(PlanValue["samples"].items())
        if Selection["application"] == "solidworks"
        and (
            PlanValue.get("solidworks_batch_version") == 1
            or Selection["case"]["recipe"] in KRecipeBuilders
        )
    ]
    BatchSize = PlanValue.get("solidworks_batch_size", KLegacySolidBatchCases)
    if type(BatchSize) is not int or not 1 <= BatchSize <= KSolidBatchCases:
        raise ValueError("invalid saved SOLIDWORKS batch size")
    # saved plans predating capture retry keep their recorded single-attempt job definitions
    Attempts = PlanValue.get("solidworks_capture_attempts", 1)
    if Attempts not in (1, 3):
        raise ValueError("invalid saved SOLIDWORKS capture attempts")
    batches = Partition(Samples, BatchSize)
    host_pin = None
    if any(s["case"].get("document_kind", "part") != "part" for s in Samples):
        host = read_record(Directory / "SolidWorksHost.json")
        if "desktop_workers" in host or host.get("verification_mode") != "fresh_process":
            raise ValueError("document jobs require fresh process capture")
        host_pin = digest(host)
    owners = {}
    Submissions = []
    with Ledger(Directory / "Store") as StateValue:
        for Batch in batches:
            CaseRecord = {"schema_version": 1, "samples": Batch}
            edges = BindParents(Batch, owners) if host_pin else {}
            if host_pin:
                CaseRecord.update(schema_version=2, host_sha256=host_pin)
            Common = {"tool_version": PlanValue["source_revision"], "rule_version": "catalogue-recipe-builders@1"}
            capture = BatchCapture(CaseRecord, PlanValue["inputs_sha256"], Common["tool_version"], Resource, Attempts, edges)
            Binding = capture["inputs"]["cases"]
            BindGrid(StateValue, Binding, StateValue.objects.put_record(CaseRecord))
            CaptureJob = capture["id"]
            Jobs = [capture]
            for IndexValue, Sample in enumerate(Batch):
                if host_pin:
                    owners[Identity(Sample["case"])] = (CaptureJob, f"bundle.{IndexValue}")
                assembly = Sample["case"].get("document_kind") == "assembly"
                links = ({"cases": Binding, **edges,
                          "assembly.report": {"dependency": CaptureJob, "artifact": "report"}}
                         if assembly else {})
                DecodeSeed = [CaptureJob, Sample["sample"]]
                DecodeInputs = {
                    **links,
                    "native.accepted": {"dependency": CaptureJob},
                    "bundle": {"dependency": CaptureJob, "artifact": f"bundle.{IndexValue}"},
                }
                if PlanValue.get("solidworks_native_evidence_version") == 1:
                    DecodeSeed.append("native-evidence@1")
                    DecodeInputs["native.report"] = {"dependency": CaptureJob, "artifact": "report"}
                DecodeJob = "catalogue-decode:" + digest(DecodeSeed)
                Jobs.append(
                    {
                        **Common,
                        "id": DecodeJob,
                        **({"rule_version": RULE} if PlanValue.get("mode") == "discovery" and Sample["case"].get("document_kind", "part") == "part" else {}),
                        "kind": "catalogue.decode",
                        "depends_on": [CaptureJob, *sorted({edge["dependency"] for edge in edges.values()})] if assembly else [CaptureJob],
                        "inputs": DecodeInputs,
                        "options": {"application": "solidworks"},
                    }
                )
                Submissions.append(
                    {
                        "samples": [Sample["sample"]],
                        "capture": [CaptureJob],
                        "decode": DecodeJob,
                    }
                )
            StateValue.submit_many(Jobs)
    return Submissions
