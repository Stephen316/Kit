# Offline resume must retain its programme mode

## Expectation

Resuming a saved offline catalogue retains its existing serial programme mode unless capture priority was explicitly requested.

## Actual behavior

The programme router enabled capture priority for every resume without desktop batch arguments. An offline run could therefore enter native capture-priority orchestration despite having no recorded capture-priority controller.

## Workaround

Default new native catalogue programmes to capture priority as before. On resume or control, infer that mode from the existing capture-priority controller binding, while retaining an explicit capture-priority request. The catalogue still validates its saved plan and controller binding. A separate programme process with a stubbed catalogue boundary reproduced the routing and checked the three modes without launching CAD; it does not establish full programme or native acceptance.
