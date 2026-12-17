# Capture environment directories do not isolate HKCU

## Expectation

Separate `USERPROFILE`, `APPDATA`, and `LOCALAPPDATA` directories can appear sufficient to isolate SOLIDWORKS startup settings.

## Actual behavior

The capture launcher uses `CreateProcessW` with the current token.
HKCU belongs to that token, independent of the environment directory strings.
The inspected three-worker host also explicitly names the operator's existing profile directories.
Editing its `AddInsStartup` keys would therefore change the interactive profile.

## Workaround

Prepare a dedicated capture account and run its guard and workers in that account's session.
Use the [capture profile tool](../../../../../re/automation/Operations/CaptureGuard/Profiles/StartupProfile.md) to record and reverse the scoped change.
The tool refuses a shared account and checks the capture SID before native launch.
Changing the setting has not been proved to prevent the startup crash.
