# Ordinary fillet claims and native receipts use normalized recipe data

The raw `fillet-constant` request can omit the sketch basis and direction.
Normalization fills those values before `ProgressCapture.CaseKey` hashes the
case. A raw case key can point at a different claim. Pin and hash the case
returned by the capture revision's normalizer when tracking owner charges.

The native batch puts the measurements and authoring receipt under the
configured recipe directory. Reusing the crossed-offset verifier for a fillet
must resolve those files under `fillet-constant`. The saved configuration
and independent reopen checks then replay the same native custody. See the
[ordinary tangent dispatch cycle](../../../../../Changes/Research/Inference/Offsets/WorkingTangentDispatch.md).
