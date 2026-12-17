# Assembly report bindings

The controller can deliver the same capture report through both assembly.report and native.report. Counting native.report as a prerequisite broke exact dependency comparison in CheckDocumentJobs. AssemblyInputs now verifies both bindings and their bytes before separating reports from parent inputs. The shared process check rejects a changed artifact role, swapped component inputs and a modified report.
