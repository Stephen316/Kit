const Crypto = require("node:crypto");
const { Aggregate } = require("../../../.github/scripts/CiReports.cjs");
const { BuildReports } = require("./ReportInputs.cjs");

const CaseName = process.argv[2];
const Inputs = BuildReports(
  "queue-run",
  "pending",
  "Merge queue acceptance",
  CaseName === "allowed-skip" ? 5 : 4,
);
const QueueRun = Inputs.Runs.find(
  (Run) => Run.conclusion === "pending" && Run.status === "in_progress",
);
if (!QueueRun) throw new Error("Fixture has no pending queue run");

const Start = Date.parse("2026-11-26T12:00:00Z");
let Clock = Start;
const RealTimeout = setTimeout;
Date.now = () => Clock;
global.setTimeout = (Callback, Delay) => {
  process.stdout.write(`sleep ${Math.round(Delay / 1000)} s\n`);
  Clock += Delay;
  if (CaseName === "failure" && Clock - Start >= 60000) {
    const FailedCheck = Inputs.Checks.find(
      (Check) => Check.name === "Merge queue acceptance",
    );
    FailedCheck.status = "completed";
    FailedCheck.conclusion = "failure";
  }
  return RealTimeout(Callback, 0);
};

const Remaining = { pacing: 600, exhausted: 450 }[CaseName] ?? 1000;
let Gates = 0;
let Reads = 0;
let Charged = 0;
let SeedQuery;
let Injected = false;
const RetryCases = ["page-limit", "read-limit", "lag"] ;
const Github = {
  graphql: async () => ({ repository: { mergeQueue: null } }),
  rest: {
    actions: { listWorkflowRunsForRepo: "listWorkflowRunsForRepo" },
    checks: { listForRef: "listForRef" },
    rateLimit: {
      get: async () => ({
        data: {
          resources: {
            core: {
              limit: 1000,
              remaining: Remaining,
              reset: Math.floor(Start / 1000) + 3600,
            },
          },
        },
      }),
    },
  },
  paginate: async (Method, Request, Mapper) => {
    if (Method !== "listWorkflowRunsForRepo") {
      if (Gates >= 2 && CaseName === "read-limit" && !Injected) {
        Injected = true;
        throw Object.assign(new Error("rate limit"), { status: 429, response: { headers: { "retry-after": "1" } } });
      }
      if (Gates === 2 && CaseName === "lag") return Inputs.Checks.map((Check) => Check.name === "Test suite / Shard (2)" ? { ...Check, status: "in_progress", conclusion: null } : Check);
      return Inputs.Checks;
    }
    Reads += 1;
    SeedQuery ??= Request;
    const Response = { data: Inputs.Runs, headers: { etag: "W/1" } };
    return Mapper ? Mapper(Response) : Response.data;
  },
  request: async (Route, Request) => {
    if (Route === "GET /repos/{owner}/{repo}/actions/runs/{run_id}/jobs") {
      const Run = Inputs.Runs.find((Item) => Item.id === Request.run_id);
      const Jobs = Inputs.Checks.filter(
        (Check) => Check.check_suite?.id === Run.check_suite_id,
      ).map(({ id, name, status, conclusion }) => ({
        id,
        name,
        status,
        conclusion,
      }));
      if (CaseName === "page-limit" && Gates >= 2 && Jobs.some((Job) => Job.name === "Test suite / Shard (2)")) {
        if (Request.page === 1) {
          while (Jobs.length < 100) Jobs.push({ id: 100000 + Jobs.length, status: "in_progress" });
        } else if (!Injected) {
          Injected = true;
          throw Object.assign(new Error("rate limit"), { status: 429, response: { headers: { "retry-after": "1" } } });
        } else return { data: { total_count: 100, jobs: [] }, headers: {} };
      }
      const Digest = Crypto.createHash("sha256")
        .update(JSON.stringify(Jobs))
        .digest("hex");
      const Tag = `W/"${Digest}"`;
      if (Request.headers["if-none-match"] === Tag)
        throw Object.assign(new Error("Not Modified"), { status: 304 });
      process.stdout.write(`jobs read ${Request.page}\n`);
      return {
        data: { total_count: CaseName === "page-limit" && Jobs.length === 100 ? 101 : Jobs.length, jobs: Jobs },
        headers: { etag: Tag },
      };
    }
    if (Route !== "GET /repos/{owner}/{repo}/actions/runs")
      throw new Error(`Unexpected request ${Route}`);
    if (
      Object.entries(SeedQuery).some(([Name, Value]) => Request[Name] !== Value)
    )
      throw new Error(
        "Conditional poll must use the startup listing parameters",
      );
    Gates += 1;
    process.stdout.write(`poll ${Math.round((Clock - Start) / 1000)} s\n`);
    if (Request.headers["if-none-match"] !== "W/1")
      throw new Error("Every poll must send the startup ETag");
    if (Gates === 1 && CaseName === "pacing") {
      Charged += 1;
      return { data: { workflow_runs: Inputs.Runs }, headers: { etag: "W/1" } };
    }
    if (Gates === 2 && CaseName === "allowed-skip")
      Object.assign(Inputs.Checks.find((Check) => Check.name === "Test suite / Platform (windows-2025) / shard-5"), { status: "completed", conclusion: "skipped" });
    if (Gates === 2 && ["job-failure", "page-limit", "read-limit", "lag", "bad-skip"].includes(CaseName))
      Object.assign(
        Inputs.Checks.find((Check) => Check.name === "Test suite / Shard (2)"),
        { status: "completed", conclusion: CaseName === "bad-skip" ? "skipped" : "failure" },
      );
    if (RetryCases.includes(CaseName) && Gates > 2) throw Object.assign(new Error("Not Modified"), { status: 304 });
    if (Gates <= 2 && !(CaseName === "failure" && Clock - Start >= 60000))
      throw Object.assign(new Error("Not Modified"), { status: 304 });
    if (Gates === 3 && CaseName === "ratelimit")
      throw Object.assign(new Error("API rate limit exceeded"), {
        status: 403,
        response: {
          headers: {
            "x-ratelimit-remaining": "0",
            "x-ratelimit-reset": String(Math.floor(Clock / 1000) + 600),
          },
        },
      });
    if (Gates === 3 && CaseName === "secondary")
      throw Object.assign(
        new Error("You have exceeded a secondary rate limit"),
        {
          status: 429,
          response: { headers: { "retry-after": "60" } },
        },
      );
    if (Gates === 3 && CaseName === "forbidden")
      throw Object.assign(new Error("Resource not accessible by integration"), {
        status: 403,
        response: { headers: {} },
      });
    Charged += 1;
    QueueRun.status = "completed";
    QueueRun.conclusion = CaseName === "failure" ? "failure" : "success";
    return { data: { workflow_runs: Inputs.Runs }, headers: { etag: "W/2" } };
  },
};

const Summary = {
  addHeading(Value) {
    process.stdout.write(`${Value}\n`);
    return this;
  },
  addTable() {
    return this;
  },
  async write() {},
};
Aggregate({
  github: Github,
  context: {
    eventName: "merge_group",
    sha: "a".repeat(40),
    runId: 500,
    repo: { owner: "TryUniCAD", repo: "Kit" },
    payload: {
      repository: { id: 1 },
      merge_group: {
        base_ref: "refs/heads/main",
        head_sha: "a".repeat(40),
        head_commit: { timestamp: new Date(Start).toISOString() },
      },
    },
  },
  core: {
    summary: Summary,
    info: (Value) => process.stdout.write(`${Value}\n`),
  },
})
  .then(() =>
    process.stdout.write(
      `gates ${Gates}; charged ${Charged}; reads ${Reads}\n`,
    ),
  )
  .catch((Failure) => {
    process.stderr.write(`${Failure.message}\n`);
    process.stdout.write(`detected ${Math.round((Clock - Start) / 1000)} s\n`);
    process.exitCode = 1;
  });
