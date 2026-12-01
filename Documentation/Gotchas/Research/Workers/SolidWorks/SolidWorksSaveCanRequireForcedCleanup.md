# A SOLIDWORKS save can leave the owned application running

A private Windows worker saved the exact source-order P03 width edit and
restore without errors. It recorded zero open documents. The worker still
needed to force the owned process to exit after the normal close attempt.
The measurement receipt records the forced exit separately from the geometry.

Require a normal exit through a retained process handle for the lifecycle
result. An independent direct COM retry opened new controls, remeasured the
two driving edits, saved both states and reopened the saved bytes. All ten
owned processes exited with code zero. The retry establishes a healthy
lifecycle for the repeated operations.

[Failed attempt and measured retry](../../../../../re/solidworks/measurements/2026/P03WidthHeightLifecycle.json)
