# CodeQL query rules are extension components

CodeQL places many rule descriptors under tool.extensions rather than driver.rules.
Resolve result.rule.toolComponent.index before matching its ruleId. A missing,
invalid or duplicate descriptor must remain blocking; never classify by an
unverified result label alone. Queue run 46698291100 retained 57 quality results
as blocking because the original resolver searched only the driver.
