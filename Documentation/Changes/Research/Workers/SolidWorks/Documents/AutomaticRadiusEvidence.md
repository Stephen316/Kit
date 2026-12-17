# Automatic radius evidence selection

Omit learning.radius_owner.comparison from the launcher profile to discover reports from the configured ProgressCapture owner. The previous explicit comparison remains supported. The selector checks the snapshot, case identity, host, request, admission, batch, native configuration, receipts, measurements and archive bytes. It stores first-use comparison pins in ComparisonPins under the owner profile directory. This relies on a trusted local capture store. Preserve the pins across restarts.

Challenges.json records matched and refused comparisons. Reports disagreeing on a source keep the field in conflict. The selector does not launch a new native process or extend the rule to unknown layouts.

Revision 5514a0a0bf735401c740f6810733e30085c3426c processed three files with no manual comparison configured. It found two capture claims. The stock and fresh baseline radii matched at 0.25 and 1.8115234375 mm. A 2 mm switch case shared controls with training and remained an unverified candidate. All three documents retained other findings.
