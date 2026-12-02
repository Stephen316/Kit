# Collecting the P03 Origin profile state contrasts

The [frozen request](OriginProfileStateRequest.json) changes one native operation at a
time, reopens its saved copies in fresh SOLIDWORKS processes, and locates the
serialized Origin word in the exact retained files. The collector runs on the sole
licensed owner desktop with SOLIDWORKS **34.4.1.1011** and uses the existing
SOLIDWORKS controller's oracle lease, held process, launch tickets, bounded capture,
and owned-process cleanup.

## Exact input and offline check

The request SHA-256 is `210bb1add59d0c3058aaeeea3a900bd65274fe481b78e8a07bff5fc9444578b1`.
The stock is
`re/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT`
at Git revision `466dcb172dfa3803463e07ccde963ba01671d200`, with SHA-256
`db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357`.
The tool reads the sample, receipt and measurements as Git blobs from that exact
revision. It checks all three hashes and checks that the receipt links the stock
and measurement hashes.

From the exact collector checkout, use the repository Python environment:

```powershell
python -B re/automation/RunSolidWorksOriginState.py --verify-request
```

The stock check verified the active `Default` lane, Origin owner span `[4619, 5554)`,
state value `102` at offset `5538` with width four, and resolved Front tree ID
`2` with support timestamp `1792426604`. It also verified the separately owned
`RectangleSketch` opening and trailer and decoded the `width_mm` scalar as
`0.040 m`. This check never imports the native controller.

## Licensed owner handoff

Use the integrated package head containing this hook and the shared
`LaunchPhase(..., Command=...)` seam, with the normal research and Windows
development dependencies installed. The measured registered executable hash is
`200ac2597814daaead89c1de698a45341850fa2fe0d8c094debb316009e7ea7f`.
Allocate a private output directory name outside the checkout with an existing
parent. Keep the desktop clear before starting. The optional compile-only command
checks the exact installed interops and does not dispatch a native phase.

```powershell
$Revision = (git rev-parse --verify HEAD).Trim()
$ExecutablePath = '<absolute registered SLDWORKS.exe path>'
$WindowsPowerShell = Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
$Launcher = 're/automation/CaptureTools/SolidWorksAuthoring/RunOriginState.ps1'
& $WindowsPowerShell -NoProfile -NonInteractive -STA -File $Launcher -ExecutablePath $ExecutablePath -CompileOnly
python -B re/automation/RunSolidWorksOriginState.py --collector-revision $Revision --output '<new private output directory>' --timeout-seconds 300
```

The command pins the exact Git checkout and installed components in `Plan.json`.
The stock before and after each come from the same immutable bytes in separate
processes. Six independent stock phases issue two save-only actions, one
rebuild-before-save action, or one of the three edits. The save-only phases call
`IModelDocExtension.SaveAs(Silent|Copy)` without an explicit rebuild call.
SOLIDWORKS can perform internal work during a save. Each edit also saves its
restored state under a separate directory. Every save has an independent read-only
reopen with matching before/after hashes. The 17 processes include both stock
brackets, six initial phases and nine reopens.

Retain `Request.json`, `Plan.json`, all phase `Ready.json`, `Launch.json`,
`Raw.json` and `Receipt.json` records, the exact SLDPRT outputs, their
`TypedEvidence.json` sidecars, and `OriginStateEvidence.json`. Preserve the logs
and `Failure.json` on refusal. All observation files share the same basename
so filename changes cannot vary between independent saves or readbacks.
Diff ranges are half-open in the decompressed streams. Equal-length streams
record runs of changed bytes, and unequal-length streams record the range between
the shared prefix and suffix. The full files and stream digests retain the
evidence for a different alignment. Record visibility as unresolved when the
API action fails, the requested state cannot be read back, restoration or
fresh persistence fails, or non-target controls differ. A typed parser refusal
also remains visible in its sidecar.

The collector was checked offline against the pinned stock. Its licensed interop
compilation and native phases are pending the owner run. Even a distinct,
restored serialized value is a persisted correlation. To interpret it, attach
the independent REA trace described in [Origin field evidence](../../records/OriginProfileStateEvidence.md).
Bind the four bytes to the receiving runtime object and record reads,
mutations, and consumers in both load and save, including a no-op save.
Keep binary hashes and trace evidence IDs in the research record. Keep licensed
binaries and vendor listings outside the checkout.

The visibility calls and Save Copy flag follow the SOLIDWORKS API documentation.
[View menu](https://help.solidworks.com/2012/English/Api/swconst/DP_ViewToolbarMenu.htm),
[sketch visibility](https://help.solidworks.com/2026/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IModelDoc2~UnblankSketch.html),
[save options](https://help.solidworks.com/2025/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swSaveAsOptions_e.html)
