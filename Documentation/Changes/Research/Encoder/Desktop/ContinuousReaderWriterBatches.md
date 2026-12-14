# Durable continuous reader-writer batches

Task `A08-ContinuousReaderWriter` adds a durable controller for repeated finite SOLIDWORKS reader-writer batches. It does not change the catalogue programme or its coverage requirements.

Run the controller from a clean trusted checkout with the same supported source and licensed part template used by the finite desktop batch:

```powershell
python CHECKOUT/re/automation/EncoderRoundTrip/DesktopProgramme.py --root CHECKOUT --directory RUN --source SOURCE --template TEMPLATE --depth-mm 12.31 --depth-mm 18.73 --max-seconds 28800
```

The controller repeats the requested depth cohort in fresh numbered batch directories. Each batch uses the existing finite programme defaults, native controls, measurements, fresh reopen and recovery receipts. The controller admits the next batch only after the previous finite command exits successfully with a `passed` batch result. Extra finite batch options are saved and forwarded. `--batches N` limits the total admitted batch count across resume. Without either limit, the controller continues until a draining control or failure. Repeating a cohort measures continued execution; it does not expand format coverage or establish generalization.

```powershell
python CHECKOUT/re/automation/EncoderRoundTrip/DesktopProgramme.py --directory RUN --status
python CHECKOUT/re/automation/EncoderRoundTrip/DesktopProgramme.py --directory RUN --pause
python CHECKOUT/re/automation/EncoderRoundTrip/DesktopProgramme.py --directory RUN --resume
python CHECKOUT/re/automation/EncoderRoundTrip/DesktopProgramme.py --directory RUN --stop
```

Pause, stop and the duration limit drain the active finite batch. They never kill an active native process. The duration limit applies to each controller invocation and can overrun while its active batch completes. Stop prevents later resume. Pause can be resumed with unchanged saved inputs and runtime. An operating system file lock prevents concurrent controllers for one programme directory. Native application ownership outside that directory remains an operator responsibility.

`DesktopProgrammePlan.json` pins the checkout revision, source and template bytes, finite entry point, depths and forwarded arguments. `DesktopProgrammeResult.json` reports live status and `DesktopProgrammeRuntime.json` identifies the next runtime revision. Each `BatchNNNNNNReceipt.json` binds the plan, child exit, log, batch result and optional correction report hashes. Resume validates sealed evidence before admitting another batch. An interrupted, unsealed child blocks resume because its native process may still own the application. Inspect and drain that work through its owner, retain its evidence, and start a new programme directory.

A failed batch stops continuation. The separately delivered correction command can publish `CodecCorrection/Result.json`. Pending offline candidates stop for independent native acceptance. An accepted deployment must bind the original failure and source revision, preserve source/template hashes, pass the trusted native evidence verifier for the exact requested depth cohort, and have a clean candidate checkout at its recorded revision. The next batch then runs from that candidate checkout. Sealed correction reports reconstruct this handoff on resume. For a later accepted correction, retain the original sealed pending report and use `--resume --accept-correction ABSOLUTE_REPORT` with a separate completed correction directory containing its failure and native evidence. The controller validates that evidence and appends `BatchNNNNNNHandoff.json`, which binds the original sealed receipt and the accepted report without replacing either. Resume reconstructs and revalidates supplemental handoffs. The original failed batch remains unchanged and is excluded from the passed count. This controller never applies a patch or treats an offline candidate as accepted native output.

## Verification

New process integration checks use a separate Git checkout and a real protocol child process without CAD. They cover repeated batches, terminal limits, sealed evidence tampering, failed batches, pending native correction, pause draining, input drift and stop controls. They are part of the existing complete-suite discovery and merge-queue execution path. Initial hosted collection exposed a duplicate test basename; the new module has a unique name. Fresh hosted execution remains pending. The initial reviewer-process check also reproduced the separately owned [PR 516 generated-input budget boundary](https://github.com/TryUniCAD/Kit/pull/516); its existing assertions and policy limits remain unchanged in this delivery. No fresh native acceptance or production conversion qualification is claimed.
