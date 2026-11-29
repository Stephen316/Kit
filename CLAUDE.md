# Agent guidance

Follow [AGENTS.md](AGENTS.md). Agents MUST activate the repository's only skill,
[standard-pr-practice](.agents/skills/standard-pr-practice/SKILL.md), every time they
work on this repository, before any task, including investigation, documentation,
skill edits, implementation, and PR follow-up. Read every reviewer and its trigger
from the `Reviewers` array in the sole source of truth,
[ReviewBot.json](.agents/skills/standard-pr-practice/ReviewBot.json).
Review runs only after an authorized mention. Opening or updating a PR does not request it.
When work is nearly ready, needs approval, or is being prepared for merge,
post one complete `AccountReview.MentionCommands` entry from that registry as a new PR comment.
Check for an existing request on the current head before posting; request again after material repairs are ready.
Never invoke removed reviewers or slash commands.
Verify the configured app reviewed the current head; a request or reaction is not approval.

Follow the [documentation and gotcha rules](AGENTS.md#documentation-and-gotchas).

Follow [planning and scope claims](AGENTS.md#planning-and-scope-claims) before choosing
work or launching agents. Keep the project, owning registers, catalogue links and
generated planning views current with scope, ownership, schedule and evidence changes.

Agents MUST read and abide by the
[CAD success criteria](Documentation/Reference/Operations/CadSuccessCriteria.md) before any CAD
parsing, writing, conversion, verification, or reverse-engineering work, and before claiming that any
CAD output works. Every criterion is mandatory: no donor data, no CAD runtime, lossless, fully
parametric, vendor loadable, application usable, measured acceptance, honest attestation, complete
implementation, generalization, and traceable knowledge. Agents tasked with reverse engineering MUST
first read the [reverse-engineering instruction book](re/Playbook/README.md) in full and follow it.
See [CAD success criteria and reverse engineering](AGENTS.md#cad-success-criteria-and-reverse-engineering).

Follow [the agent planning workflow](Documentation/Planning/AgentWorkflow.md) for schedule selection, claims, evidence updates and handoff.
