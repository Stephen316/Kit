# Declared C# pack can fall back to the bundled version

## Expectation

A trusted configuration pinned to `codeql/csharp-queries` 1.9.2 runs that pack in the C# CodeQL job.

## Observed behavior

A hosted job loaded the 1.9.2 suite references but selected the action's 2.26.3 bundle and ran its bundled C# pack 1.9.1. The pack download reported nothing downloaded. The retained SARIF identified the older executed pack, whose same-type-cast query lacks the later unknown-type guard. Configuration text alone did not establish execution.

## Workaround

Supply the official 2.26.4 bundle through the action's supported `tools` input after verifying the pinned archive digest. Check the selected CLI and SARIF query-pack version, retain every finding and fail closed on a mismatch. Do not copy or suppress queries. See [the change entry](../../../../Changes/Ci/Security/VerifiedCsharpCodeqlBundle.md) and [the earlier observed mismatch](../DeclaredQueryPackCanDifferFromExecuted.md).
