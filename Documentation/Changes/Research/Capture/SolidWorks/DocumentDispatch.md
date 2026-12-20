# Restore document planning and isolate unavailable source parts

Use the existing schema 2 document demonstrator request in discovery mode.
The compiler now selects the assembly or drawing program before checking
part operations. Document batches still require fresh-process capture and
the exact set of declared prerequisites.

If a previously verified part cannot be read, the planner holds its dependents.
Restore the original verified bytes and rerun planning. The existing digest,
identity, file location and receipt checks still apply. A changed baseline
remains an error.

Ten offline discovery requests reached the controller, including combined
assembly and drawing requests. Qualification and holdout refused the same
requests. The synthetic document contract checked four assembly and seven
drawing archive entries. Controller replay prepared both documents with
valid inputs. Removing the assembly-only part left the drawing ready.
Removing either shared part held both documents. Restoring each original
file reproduced the initial plan. No native document acceptance was measured.
