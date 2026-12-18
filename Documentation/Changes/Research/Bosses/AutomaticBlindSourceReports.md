# Automatic blind source report discovery

The provisional blind working-file reader now asks `WorkingReports.MatchReports`
for pinned owner-report descriptors for each source before checking its build.
Any explicitly configured descriptors remain available. Discovery and build
attestation are isolated per source: a missing build or invalid report holds
that source while other sources can still be checked. Matching a report does not
publish a rule or establish native application acceptance.

An offline simulation verified that a matching descriptor reached the attested
reader and that unknown and invalid sources were held independently. The shared
report discovery implementation and complete native-name qualification require
integration verification. No native capture was started.
