# Unattended SOLIDWORKS research runs

Run `python -B re/automation/InferenceGrid/Authoring/RunSolidWorks.py --config PATH`
with the research interpreter and a trusted JSON profile outside the checkout.
The profile contains absolute paths `root` for this checkout and `guard` for
the settled guard, the checkout commit `revision`, the Status.json SHA-256
`snapshot`, and a `reader` object containing its own root, revision and
manifest_sha256. By default DecodeJob selects every native part and assembly
in the pinned corpus. Repeat --asset for specific manifest paths. Resume
with --resume RUN_DIRECTORY and the same profile. Runs are created beside
the profile under Runs. Results.txt links document files and lists holds.
A partial run returns 3. Structural or configuration failures can stop earlier.

## Automatic retained field replay

Set `field_expansion` to an empty object in a supervisor configuration with
an independent cohort. After verification the supervisor selects one archive
per qualified rule and starts paired replay over the retained training set.
For an offline run without a cohort supply validation, validation_sha256,
baseline and store (the directory containing Exposure.sqlite3) in that object.
To reuse an existing roster also supply coverage and coverage_sha256.
Use fresh output for changed settings. An interrupted attempt stays held.
An existing pinned Coverage.json allows resuming at the paired stage.

The native run on 023db176 verified eight cases. Four rules qualified, eight
stayed held. On e40ce902 the supervisor matched the four standalone seeds and
refused a changed validation digest before starting a reader. These outputs
are research projections. Neither the launcher nor paired replay qualifies
a whole document or initiates native capture.
