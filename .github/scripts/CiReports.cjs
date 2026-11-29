const Fs = require("node:fs");
const { CiWorkflows } = require("./CiAllowlist.cjs");

async function ReadReports(Github, Context, Refs, Workflows, Gate) {
  const Repository = Context.repo;
  const LatestRuns = new Map();
  const Checks = [];
  const ReportRefs = new Set(Refs);
  for (const Ref of ReportRefs) {
    const Runs = await Github.paginate(
      Github.rest.actions.listWorkflowRunsForRepo,
      {
        ...Repository,
        head_sha: Ref,
        per_page: 100,
      },
      (Response) => {
        if (Gate && !Gate.etag) {
          Gate.etag = Response.headers?.etag;
          Gate.seed = { workflow_runs: Response.data };
        }
        return Response.data;
      },
    );
    for (const Run of Runs) {
      const Workflow = Run.path?.split("@")[0];
      const Spec = Workflows.get(Workflow);
      if (
        !Spec ||
        Run.id === Context.runId ||
        Run.head_sha !== Ref ||
        Spec.event !== Run.event
      )
        continue;
      const Key = `${Workflow}:${Ref}`;
      if (!LatestRuns.has(Key) || LatestRuns.get(Key).id < Run.id)
        LatestRuns.set(Key, { ...Run, workflow: Workflow });
    }
    Checks.push(
      ...(await Github.paginate(Github.rest.checks.listForRef, {
        ...Repository,
        ref: Ref,
        filter: "latest",
        per_page: 100,
      })),
    );
  }

  const RunsBySuite = new Map(
    [...LatestRuns.values()].map((Run) => [Run.check_suite_id, Run]),
  );
  const Rows = [];
  const Seen = new Set();
  for (const Check of Checks) {
    if (
      Seen.has(Check.id) ||
      Check.app?.id !== 15368 ||
      !ReportRefs.has(Check.head_sha)
    )
      continue;
    const Run = RunsBySuite.get(Check.check_suite?.id);
    if (!Run) continue;
    const Spec = Workflows.get(Run.workflow);
    const Required = Spec.required.includes(Check.name);
    const Preflight = Spec.preflight && Check.name === Spec.preflight;
    const Matched = Spec.matching?.some((Pattern) => Pattern.test(Check.name));
    if (
      !Required &&
      !Preflight &&
      !Matched &&
      !Spec.optional?.includes(Check.name)
    )
      continue;
    Seen.add(Check.id);
    const AllowedSkip = Spec.skip?.includes(Check.name);
    Rows.push({
      name: Check.name,
      workflow: Run.workflow,
      state:
        Check.status !== "completed"
          ? "pending"
          : Check.conclusion === "success" ||
              (Check.conclusion === "skipped" && AllowedSkip)
            ? "pass"
            : "fail",
      conclusion: Check.conclusion,
      url: Check.html_url || Check.details_url || "",
    });
  }
  for (const Run of LatestRuns.values()) {
    if (Run.status !== "completed" || Run.conclusion !== "success")
      Rows.push({
        name: Run.name,
        state: Run.status !== "completed" ? "pending" : "fail",
        conclusion: Run.conclusion,
        url: Run.html_url,
      });
  }
  for (const [Workflow, Spec] of Workflows) {
    const Expected = Spec.preflight
      ? [...Spec.required, Spec.preflight]
      : Spec.required;
    for (const Name of Expected) {
      if (!Rows.some((Row) => Row.name === Name && Row.workflow === Workflow))
        Rows.push({
          name: Name,
          state: "pending",
          conclusion: "missing",
          url: "",
        });
    }
    if (!Spec.expected) continue;
    const HasRun = [...LatestRuns.values()].some(
      (Run) => Run.workflow === Workflow,
    );
    const HasJob = Rows.some((Row) => Row.workflow === Workflow);
    if (!HasRun || !HasJob)
      Rows.push({
        name: HasRun ? `${Spec.expected} analysis` : Spec.expected,
        state: "pending",
        conclusion: "missing",
        url: "",
      });
  }
  return Rows;
}

async function PullMergeRef(Github, Context) {
  const Pull = Context.payload.pull_request;
  const Candidates = [
    Context.eventName === "pull_request" ? Context.sha : null,
    Pull.merge_commit_sha,
  ];
  const Current = (
    await Github.rest.pulls.get({ ...Context.repo, pull_number: Pull.number })
  ).data;
  if (Current.head.sha === Pull.head.sha && Current.base.sha === Pull.base.sha)
    Candidates.push(Current.merge_commit_sha);
  for (const Sha of new Set(Candidates)) {
    if (typeof Sha !== "string" || !/^[0-9a-f]{40}$/.test(Sha)) continue;
    let Commit;
    try {
      Commit = (
        await Github.rest.git.getCommit({ ...Context.repo, commit_sha: Sha })
      ).data;
    } catch (ErrorInfo) {
      if (ErrorInfo.status === 404) continue;
      throw ErrorInfo;
    }
    if (
      Commit.parents.some((Parent) => Parent.sha === Pull.head.sha) &&
      Commit.parents.some((Parent) => Parent.sha === Pull.base.sha)
    )
      return Sha;
  }
  return null;
}

const QueueShare = 100;
const QueueReserve = 500;

function RateLimitWait(ErrorInfo) {
  const Headers = ErrorInfo?.response?.headers ?? {};
  const Limited =
    ErrorInfo?.status === 429 ||
    (ErrorInfo?.status === 403 &&
      (Headers["x-ratelimit-remaining"] === "0" ||
        Headers["retry-after"] !== undefined ||
        /rate limit/i.test(ErrorInfo.message ?? "")));
  if (!Limited) return null;
  const After = Number(Headers["retry-after"]);
  if (Number.isFinite(After) && After > 0) return After * 1000;
  const Reset = Number(Headers["x-ratelimit-reset"]);
  if (Number.isFinite(Reset) && Reset > 0)
    return Math.max(1000, Reset * 1000 - Date.now() + 1000);
  return 60000;
}

async function ConditionalRead(Github, Gate, Route, Parameters, Seed) {
  Gate.cache ??= new Map();
  const Key = `${Route}?${new URLSearchParams(Parameters)}`;
  const Cached = Gate.cache.get(Key) ?? Seed;
  try {
    const Response = await Github.request(Route, {
      ...Parameters,
      headers: Cached?.etag ? { "if-none-match": Cached.etag } : {},
    });
    // Like the startup listing, a first read primes the cache and is excluded from fair-share pacing.
    if (Cached) Gate.charged = (Gate.charged ?? 0) + 1;
    Gate.cache.set(Key, { etag: Response.headers?.etag, data: Response.data });
    return { data: Response.data, changed: true };
  } catch (ErrorInfo) {
    if (ErrorInfo.status === 304 && Cached)
      return { data: Cached.data, changed: false };
    throw ErrorInfo;
  }
}

// Queued jobs can hold a run open past the queue timeout, so a failed job must trigger a full read before its run completes.
async function NewJobFailure(Github, Context, Gate, Run, Spec) {
  for (let Page = 1; ; Page += 1) {
    const { data: Data } = await ConditionalRead(
      Github,
      Gate,
      "GET /repos/{owner}/{repo}/actions/runs/{run_id}/jobs",
      {
        ...Context.repo,
        run_id: Run.id,
        filter: "latest",
        per_page: 100,
        page: Page,
      },
    );
    const Jobs = Data.jobs ?? [];
    for (const Job of Jobs) {
      if (
        Job.status !== "completed" ||
        Job.conclusion === "success" ||
        (Job.conclusion === "skipped" && Spec.skip?.includes(Job.name))
      )
        continue;
      Gate.jobFailure = true;
    }
    if (Jobs.length < 100 || Page * 100 >= (Data.total_count ?? 0))
      return Gate.jobFailure ?? false;
  }
}

async function QueueRunsSettled(Github, Context, Workflows, Gate) {
  Gate.polls = (Gate.polls ?? 0) + 1;
  const { data: Data, changed: Changed } = await ConditionalRead(
    Github,
    Gate,
    "GET /repos/{owner}/{repo}/actions/runs",
    { ...Context.repo, head_sha: Context.sha, per_page: 100 },
    Gate.etag ? { etag: Gate.etag, data: Gate.seed } : undefined,
  );
  const Latest = new Map();
  for (const Run of Data.workflow_runs) {
    const Workflow = Run.path?.split("@")[0];
    const Spec = Workflows.get(Workflow);
    if (
      !Spec ||
      Run.id === Context.runId ||
      Run.head_sha !== Context.sha ||
      Spec.event !== Run.event
    )
      continue;
    if (!Latest.has(Workflow) || Latest.get(Workflow).id < Run.id)
      Latest.set(Workflow, Run);
  }
  const Runs = [...Latest.values()];
  if (
    Changed &&
    (Runs.some(
      (Run) => Run.status === "completed" && Run.conclusion !== "success",
    ) ||
      Runs.every((Run) => Run.status === "completed"))
  )
    return true;
  let Failed = false;
  for (const Run of Runs)
    if (
      Run.status !== "completed" &&
      (await NewJobFailure(
        Github, Context, Gate, Run, Workflows.get(Run.path?.split("@")[0]),
      ))
    )
      Failed = true;
  return Failed || Gate.jobFailure === true;
}

async function QueueDelay(Github, Context, Core, Gate) {
  const Limit = (await Github.rest.rateLimit.get()).data.resources.core;
  const Window = Math.max(0, Limit.reset * 1000 - Date.now());
  const Spendable = Limit.remaining - QueueReserve;
  const Paced =
    Spendable > 0
      ? Math.ceil(
          ((Window * QueueShare) / Spendable) *
            (Gate.polls ? (Gate.charged ?? 0) / Gate.polls : Gate.etag ? 0 : 1),
        )
      : Window + 1000;
  const Delay = Math.max(30000, Paced);
  Core.info(
    `API rate limit ${Limit.remaining}/${Limit.limit} remaining; next poll in ${Math.ceil(Delay / 1000)} s`,
  );
  return Delay;
}

async function Aggregate({ github: Github, context: Context, core: Core }) {
  const IsPull = ["pull_request", "pull_request_target"].includes(
    Context.eventName,
  );
  const ReportMerge = IsPull ? await PullMergeRef(Github, Context) : null;
  const Refs = IsPull
    ? [
        Context.payload.pull_request.head.sha,
        ...(ReportMerge ? [ReportMerge] : []),
      ]
    : [Context.sha];
  const Workflows = CiWorkflows(
    IsPull,
    false,
    Context.payload.action === "opened",
  );
  const Deadline = Date.now() + 80 * 60000;
  const Gate = {};
  let Rows;
  let Pending = [];
  for (;;) {
    let Wait = null;
    try {
      if (IsPull) {
        const Current = (
          await Github.rest.pulls.get({
            ...Context.repo,
            pull_number: Context.payload.pull_request.number,
          })
        ).data;
        if (
          Current.state !== "open" ||
          Current.head.sha !== Context.payload.pull_request.head.sha
        )
          throw new Error("The PR head changed during CI aggregation");
      }
      if (
        IsPull ||
        !Rows ||
        (await QueueRunsSettled(Github, Context, Workflows, Gate))
      ) {
        Rows = await ReadReports(
          Github,
          Context,
          Refs,
          Workflows,
          !IsPull && !Rows ? Gate : null,
        );
        const Failed = Rows.filter((Row) => Row.state === "fail");
        if (Failed.length) {
          await Core.summary
            .addHeading("CI failed")
            .addTable([
              ["Check", "Conclusion", "Report"],
              ...Failed.map((Row) => [
                Row.name,
                Row.conclusion || "unknown",
                Row.url,
              ]),
            ])
            .write();
          throw new Error(
            `CI failed: ${Failed.map((Row) => Row.name).join(", ")}`,
          );
        }
        Pending = Rows.filter((Row) => Row.state === "pending");
        if (!Pending.length) break;
        Core.info(`Waiting for ${Pending.map((Row) => Row.name).join(", ")}`);
      } else
        Core.info("No candidate workflow has finished since the last read");
    } catch (ErrorInfo) {
      Wait = RateLimitWait(ErrorInfo);
      if (Wait === null) throw ErrorInfo;
      Core.info(
        `GitHub API rate limit reached; retrying in ${Math.ceil(Wait / 1000)} s`,
      );
    }
    if (Date.now() >= Deadline)
      throw new Error(
        `CI aggregation timed out waiting for: ${Pending.map((Row) => Row.name).join(", ")}`,
      );
    const Delay =
      Wait ?? (IsPull ? 30000 : await QueueDelay(Github, Context, Core, Gate));
    await new Promise((Resolve) =>
      setTimeout(
        Resolve,
        Math.min(Delay, Math.max(1000, Deadline - Date.now())),
      ),
    );
  }
  await Core.summary
    .addHeading("CI passed")
    .addTable([
      ["Check", "Conclusion", "Report"],
      ...Rows.map((Row) => [Row.name, Row.conclusion || "unknown", Row.url]),
    ])
    .write();
  if (IsPull) {
    const Pull = Context.payload.pull_request;
    const Head = (
      await Github.rest.git.getCommit({
        ...Context.repo,
        commit_sha: Pull.head.sha,
      })
    ).data;
    const Comparison = await Github.rest.repos.compareCommits({
      ...Context.repo,
      base: Pull.base.sha,
      head: Pull.head.sha,
    });
    const Directory = "PrCiEvidence";
    Fs.mkdirSync(Directory, { recursive: true });
    Fs.writeFileSync(
      "PrCiEvidence/Evidence.json",
      JSON.stringify(
        {
          format: "pr-head-tree-v1",
          workflow_event: Context.eventName,
          repository_id: Context.payload.repository.id,
          head_repository_id: Pull.head.repo.id,
          pull_number: Pull.number,
          head_sha: Pull.head.sha,
          base_sha: Pull.base.sha,
          head_tree_sha: Head.tree.sha,
          base_is_ancestor: ["ahead", "identical"].includes(
            Comparison.data.status,
          ),
          report_merge_sha: ReportMerge,
          run_id: Context.runId,
          run_attempt: Number(process.env.GITHUB_RUN_ATTEMPT),
        },
        null,
        2,
      ),
    );
  }
}

module.exports = { Aggregate };
