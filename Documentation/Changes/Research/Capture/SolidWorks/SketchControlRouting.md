# Select independent SOLIDWORKS sketch controls

Feature planning selects one declared primary for each shared catalogue key.
For an alternate sketch control, include its exact `recipe_id` in a schema 1
qualification request. For example, use the following request with the
existing catalogue authoring workflow.

```json
{
  "schema_version": 1,
  "cases": [
    {
      "application": "solidworks",
      "feature": "family:sketchpattern:circular-sketch-pattern",
      "recipe_id": "sk-rectangle-circles-independent"
    }
  ]
}
```

Use `sk-rectangle-circles-lines` for the same four independent circles with
four connecting edges. The default remains `sk-circular-pattern`. Neither
control may acquire a pattern relation. Both need fresh creation and reopen
measurements, including the predicted region count and area. Registry runs
with `structure` enabled schedule both independently unless a recipe filter
excludes them. Both include the inch-display variant in structural replay.

Discovery, investigator queries and feature campaigns continue to use the
primary. Explicit selection applies only to declared SOLIDWORKS sketch
controls in qualification. It does not expose the chamfer interventions.
A campaign pins its routing choices. Use a new directory when the pin changes
or an older campaign lacks that pin. Keep earlier attempts as evidence.

Offline planning exercised all 343 written feature keys in a generated
catalogue and nine alternate requests, including three parameter grids.
All eight shared keys resolved to their declared primaries. This did not
establish executor availability. The Fusion chamfer binding still refused
the specification pin. Unchanged routing resumed and a changed primary
preserved the saved attempt while refusing resume. The registry planned
198 recipes. Four circle configurations passed the compiled validator.
API preflight reported zero errors and 142 warnings. A synthetic controller replay kept
control-only coverage incomplete, credited the positive sample in either
order, and kept a mixed run incomplete when a control remained unresolved.
All 198 registered SOLIDWORKS recipe pins matched. Native acceptance remains
unmeasured.
