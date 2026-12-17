# Discovery research default

The scoped installer targets the December 11 combined guard and the research source at c545150cf. The installed guard selects the fresh host rung under its existing admission and fallback policy. For a newly constructed discovery cohort only, it passes the corresponding batch-owned document-reopen host and the pinned research source to preparation. It records that source on the entry for resume. Qualification and holdout use the installed source and fresh host. Existing cohort files, the independent verifier and the native acceptance gates retain their previous configuration.

Run the following PowerShell commands from this worktree as the research runtime owner. The first command is read-only. The second requires a separately coordinated drained window, the existing owner stop sentinel, closed attempts and both boundary mutexes. It publishes the content-addressed host before replacing the guard atomically. It does not launch a guard or lift admission. Repeat verification after activation and check that installed is true.

~~~powershell
$python = 'D:/Cg27A/Environment/Scripts/python.exe'
$installer = (Resolve-Path 're/automation/Operations/CaptureGuard/Boundary/ResearchDefault.py').Path
& $python -B $installer verify
& $python -B $installer activate
& $python -B $installer verify
~~~

Before a later full-release install, use the same drained window and run the restore operation, then verify that installed is false. The original full-release installer continues to require its own receipts.

~~~powershell
& $python -B $installer restore
& $python -B $installer verify-restored
~~~

The offline integration check copied the reviewed baseline into a disposable runtime, installed twice, and exercised its actual refill function for discovery, qualification and holdout. Each generated CLI invocation used prepare-only, which produced a plan without a store or native attempts. Discovery selected document_reopen and a batch owner. The two controls selected fresh_process. The installer rejected host hash drift and preserved the sealed control. The check did not run native acceptance, live activation or launch.

At guard startup the settled status supplies the complete sealed cohort set and progress counters. The installed deployment snapshot lists eight cohorts, while the settled checkpoint lists twelve. A missing baseline cohort or a non-settled checkpoint stops startup.

Restore checks the original backup against its reviewed SHA-256, reconstructs the exact installed guard in memory, and accepts only that guard or the original. It reads no routine host. The owner drain and both custody mutexes apply to restore. The verify-restored operation checks the original guard digest directly, including when a retired routine host is missing or damaged.

## Compose with startup recovery

Use the [startup recovery procedure](KnownRecoveryDefault.md) for the combined deployment.
The verification command in that checkout accepts the reviewed recovery guard and checks its payload.
Restore startup recovery first if you need to restore the earlier combined guard.

## Reproduce the offline receipt

Run in PowerShell as the Windows owner of both research source checkouts. The catalogue isolates its nested Git commands. The installer uses a command-scoped safe.directory for its own source check. This invocation bounds the disposable process test to 240 seconds. It only uses prepare-only catalogue commands.

~~~powershell
Set-Location 'C:/Users/jdhar/Desktop/Kit-main/.rescratch/OfflineRoutineDefault'
$python = 'D:/Cg27A/Environment/Scripts/python.exe'
$check = 're/automation/Operations/CaptureGuard/Boundary/CheckResearchDefault.py'
& $python -B -c "import subprocess,sys; subprocess.run([sys.executable,'-B',sys.argv[1]],check=True,timeout=240)" $check
~~~

The receipt includes discovery and fresh control plan hashes, recovered checkpoint counters, retry results, successful restoration after host corruption or loss, and refusal before replacement for unrelated guard or backup bytes.
