# Isolated mate preparation imports

The prepare-only assembly authoring path imports the shared batch runner.
In an isolated Python process the automation root alone leaves
QueueFusionPhases unavailable during import, even without a Fusion request.
Include the trusted checkout's re/automation/ApplicationWorkers directory
before importing AssemblyMatePreparation. The three-mate replay at
86e9dfaa60 completed preparation and reuse with this path.
