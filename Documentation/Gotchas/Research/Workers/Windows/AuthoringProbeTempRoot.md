# Authoring probes require the installed package and the selected temporary root

## Expectation

A locked development environment and a pytest `--basetemp` directory appear sufficient for authoring process fixtures.

## Observation

Some subprocess fixtures import `convert` before adding the checkout to their import path.
They fail when dependencies are installed with `--no-install-project` alone.
Other probes deliberately resolve their inputs inside `tempfile.gettempdir()`.
A `--basetemp` directory on another drive is outside that trusted root.

## Workaround

Install the selected checkout package into the locked test environment.
Set `TEMP` and `TMP` to the intended temporary root before starting pytest.
Place `--basetemp` below that root.
Keep the original failed reports and rerun the affected fixtures.
Do not relax the existing path-boundary checks.

The capture shutdown validation corrected these settings and obtained passing native batch preparation and transport results.
The same transport cases also passed on the unchanged base with the corrected environment.
