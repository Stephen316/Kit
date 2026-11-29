# Hosted queue delays can consume a request deadline

A five-minute request deadline did not ensure a review within five minutes.
GitHub delayed the second runner allocation until the entire request budget had elapsed.
Run [46286783853](https://github.com/TryUniCAD/Kit/actions/runs/46286783853) finished admission at 16:57:04 UTC and started preparation at 17:01:35 UTC.
The deadline check rejected preparation before any model execution.

The owner changed the deadline to a response-time target.
Preparation and review share one protected runner to avoid another allocation.
Queue delay no longer expires an otherwise valid review or prevents approval.
Revision changes still reject stale requests, and operational failure limits remain enforced.
Free hosted scheduling remains variable; acknowledgement and model startup are separate events.
