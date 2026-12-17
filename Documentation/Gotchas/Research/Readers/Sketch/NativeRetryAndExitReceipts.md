# Native retry and exit receipts

A one-attempt experiment can inherit a launcher that retries native startup. Checking only the final process receipt hides the earlier failed launches. Observing process exit also does not establish a successful exit code.

The sketch identity phase limits startup to one attempt. A failed readiness check retains its cleanup evidence and stops. Publication requires one successful startup record matching the native PID and creation time, without an error or forced cleanup. The launcher retains the held process exit code before disposing the handle, and this phase requires a typed zero code.

A real non-CAD startup-process fixture and independent verifier-process scenarios check these boundaries. No native CAD acceptance follows from protocol fixtures. See the [experiment proof](../../../../../re/automation/Acceptance/SketchIdentity/ProcessProof.json).
