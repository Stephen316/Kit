function ScopeBudget(manifest, request, unavailable, required) {
  const units = request.Settings.ReviewBudgetCents * 10000;
  const reserve = Math.max(10000, Math.floor(units / 4));
  const limit = Math.max(0, Math.min(830000, units - reserve - 32768));
  const fixed =
    Buffer.byteLength(
      JSON.stringify({
        policy: manifest.scoped_policy,
        inputs: manifest.scoped_inputs,
        references: manifest.scoped_references,
        title: request.Evidence.title || "",
        description:
          Buffer.byteLength(JSON.stringify(request.Description || "")) <= 20000
            ? request.Description || ""
            : (request.Description || "").slice(0, 2000),
        generated_unverified: manifest.generated_unverified,
        unavailable,
        inventory: required,
      }),
    ) + 32768;
  const scope = manifest.review_scope;
  while (
    scope.files.length &&
    fixed + Buffer.byteLength(JSON.stringify(scope)) > limit
  ) {
    scope.files.pop();
    scope.selected_files = scope.files.length;
    scope.outside_scope_files = scope.changed_files - scope.selected_files;
    scope.selected_bytes = scope.files.reduce(
      (total, file) => total + Buffer.byteLength(JSON.stringify(file)),
      0,
    );
  }
  scope.budget = {
    prompt_limit_bytes: limit,
    reserved_output_units: reserve,
    overhead_units: 32768,
    run_units: Math.max(1, units - 32768),
    can_run:
      Boolean(scope.files.length || manifest.scoped_inputs.files.length) &&
      fixed + Buffer.byteLength(JSON.stringify(scope)) <= limit,
  };
}

module.exports = { ScopeBudget };
