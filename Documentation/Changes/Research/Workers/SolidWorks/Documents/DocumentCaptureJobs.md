# Controller jobs for SOLIDWORKS document demonstrators

Use the existing RunFeatureCatalogue.py authoring entry point with a SOLIDWORKS catalogue, its SHA-256, an unused directory, `--author-samples --capture-mode discovery --authoring-grid baseline --authoring-cases REQUEST.json` and `--prepare-only` for offline planning. Use either or both names in the following request.

```json
{"schema_version":2,"document_demonstrators":["assembly","drawing"]}
```

With a prepared native host, the existing owner and supervisor govern execution. Document jobs require explicit fresh_process verification. Desktop workers, routine reopen, holdout, qualification, additional parameters and grid expansion are refused. The existing native readiness and application resource controls still apply. Use the existing resume procedure with the same revision, plan and runtime configuration.

The plan includes all distinct prerequisite captures. At default batch size, three parts share a batch and the two documents have separate jobs. Each accepted parent result binds a report and a per-case archive bundle. The worker checks session and source pins, host and case identities, clean exit, fresh verification, artifact hashes and baseline receipts. It stages a private copy without following original report paths. Failed parent cases do not contribute a bundle. Unavailable dependents wait for evidence and do not consume chunk slots needed by eligible work.

Capture decoding uses the assembly format for SLDASM. Drawing semantics remain unsupported. These demonstrators never claim catalogue coverage. They do not establish native verification, independent qualification or portable conversion. Captured assemblies may still require external component resolution.

## Verification

At revision `459473b269ee9d0777a831b4d9e85a25010f192b`, 152 process checks passed. ReadSolidPins verified 306 sources. The synthetic ledger exercised bundle restoration, mismatched and modified inputs, resubmission, a rejected prerequisite and bounded chunk selection. Both documents reached preparation on success and only the independent drawing did after the assembly-only prerequisite was rejected.

The actual supervisor ran and resumed with the application resource disabled. Its three capture jobs and five decode jobs retained seven dependency links and zero attempts. The submissions digest remained `354d9cf98a11dd16ac7940edcd7f69de84b4ef61a735399e75f045baed07fb63`. The result remained coverage_incomplete, with zero native verifications. A separate pinned assembly smoke read retained 54 unresolved findings across 99 records. No licensed application ran.
