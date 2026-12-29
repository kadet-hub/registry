# Kapitan generator marketplace: Gate, Gate integrity and review

Status: Approved
Code: `gate/run`, `policy/maintainers.txt`, `tests/fuzz/`, `.clusterfuzzlite/`, `.github/workflows/{gate,gate-comment,scorecard,codeql,fuzz,request-review}.yml`, `.github/CODEOWNERS`, `.github/ruleset*.json`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: which code and permissions the gate runs with, who may change what, and
how a pull request is reviewed and merged.

Rules from other files that apply:
- [gate-sandbox.md](gate-sandbox.md) SEC-13 (the output diff in the review comment)

## Gate integrity

The gate runs as a `pull_request` workflow (DEC-53). GitHub takes the
workflow file from the pull request's merge commit. Every job checks out
`pull_request.base.sha`, so the scripts, policy files and local actions it
runs are those of the base commit. A run for a fork gets a read-only token
and no secrets, whatever the workflow asks for. The comment job needs
`pull-requests: write` and therefore runs in `gate-comment.yml` on
`workflow_run`, which GitHub takes from `main` (GI-4).

The diagram shows how a pull request gets from its push to the merge.

```mermaid
flowchart TD
  accTitle: From a pull request to its merge
  accDescr: The gate workflow runs the gate job and, for a recipe whose checks passed, the renders job. When the run is complete a second workflow posts the report. Both jobs are the required checks. The ruleset enforces the approval of REV-1 and not the one of REV-4. Cancelled runs, Renovate's own merges and the admin bypass are left out.
  pr["Pull request opened, reopened or pushed to"] --> outside{"Outside contributor?"}
  outside -->|yes| allow["A maintainer approves the workflow run"]
  outside -->|no| gate["Job gate: scripts of the base commit judge the entry (GI-1)"]
  allow --> gate
  gate --> recipe{"Recipe whose checks passed?"}
  recipe -->|yes| renders["Job renders (REC-9)"]
  recipe -->|no| skipped["renders is skipped"]
  renders --> done["Run completed"]
  skipped --> done
  done --> comment["gate-comment posts the report (GI-4, REV-2)"]
  done --> passed{"gate passed, renders passed or skipped? (GI-5)"}
  passed -->|no| fix["No merge"]
  passed -->|yes| merge["Merge once approved (REV-1, REV-4)"]
```

The workflow file is the one part of the gate a pull request controls. An
edited `gate.yml`, or an added workflow with a job named `gate`, reports
a `gate` check from GitHub Actions in this repository, and that satisfies
the required check (GI-5). Both edits change `.github/`, so the pull
request still needs the code owner's approval (REV-1).

The repository requires approval for workflow runs of all outside
contributors. A fork's gate therefore starts only after a maintainer
approves its runs. The approval exposes nothing, because the run has a
read-only token and no secrets.

Maintainers are the GitHub numeric user IDs in `policy/maintainers.txt`,
which only a maintainer pull request changes (GI-2, REV-1).

- GI-1: Every job of the gate workflow MUST check out the verified base
  commit and MUST NOT check out or execute pull request or queue candidate
  content. The base is `pull_request.base.sha` until queue activation under
  DEC-14, then independently verified for the pull request or queue
  candidate by the trusted workflow. The gate reads the changed entry file
  through the API, parses it with a safe YAML loader and validates it against
  `policy/entry.schema.json`.

  Until queue activation the workflow file itself comes from the merge
  commit, as for every `pull_request` workflow. Gate integrity says what
  covers it.

  - Test: manual: AC-9 run on #9 (2026-10-08, `pull_request_target`);
    workflow job `gate` on the pull request that moved it to `pull_request`;
    queue activation: AC-17
  - Since: #8; `pull_request` and the base checkout: this change; queue activation: not implemented

- GI-2: A pull request from a non-maintainer MUST add or modify exactly one
  file, `generators/<name>.yaml` with `<name>` equal to the entry's `name`.
  Deletions and renames are maintainer pull requests.
  - Test: `gate/test_check_entry.py::Files`
  - Since: #8

- GI-2a: A pull request from Renovate, identified as in REG-5, MAY instead
  modify only pin files: the `Dockerfile` under `sandbox/` and
  `.clusterfuzzlite/`, the `requirements.in` and `requirements.txt` under
  `sandbox/`, `sandbox/krab/`, `scan/` and `.clusterfuzzlite/`,
  `scan/static-scan`, `sandbox/gopclntab/check`, `sandbox/gitlab-ci.yml`,
  `demo/image.env`, `demo/src/kadet_try/__init__.py`,
  `catalog/playground/package.json`, `catalog/playground/package-lock.json`,
  `.github/workflows/*.yml` and `.github/actions/*/action.yml`.

  The gate then passes without an entry, and the selftests run the bumped
  tools. A major update still needs a maintainer's approval and code owner
  review (REV-1); other updates merge once every check passed (REV-5). `renovate.json`, `policy/` and the gate's scripts
  stay maintainer pull requests. `sandbox/gopclntab/check` holds the pin of
  the Go image and runs in `sandbox-advisories`, not in the gate.
  `demo/src/kadet_try/__init__.py` holds the recipe pin of the demo
  (CAT-85), which the `try` workflow runs. The `playground` workflow tests
  the two npm files.

  - Test: `gate/test_check_entry.py::Files`
  - Since: #38, #243; `sandbox/gopclntab/check`, `demo/image.env`: #818; the demo's recipe pin and the playground's npm files: #842

- GI-3: Gate jobs MUST run with `permissions: contents: read`, no secrets and
  no `id-token` permission, and MUST pass no runner environment into the
  sandbox.
  - Test: none (partial: `gate.yml` permissions, which zizmor audits in `workflow-lint`)
  - Since: #8

- GI-4: The job that posts the review comment (REV-2) MUST run in
  `gate-comment.yml` on `workflow_run` of `gate`, with
  `pull-requests: write` and `actions: read` only. It MUST check out
  nothing, MUST take the pull request from the API as the one open pull
  request whose head is the run's head commit, and MUST consume nothing but
  the result files and job results of the `gate` and `renders` jobs,
  rendered as escaped text.

  `actions: read` lets the job read the artifacts and jobs of the gate
  run. A fork's gate run cannot comment itself, because its token is
  read-only. `workflow_run` lists no pull request for a run from a fork,
  so the job finds it as `compile-diff-comment` does (CD-6). The job
  starts only once `gate-comment.yml` is on `main`.

  - Test: none (partial: `gate-comment.yml` job permissions)
  - Since: #12; `renders`: #389; `workflow_run`: this change

- GI-5: Until queue activation under DEC-14, the required status checks
  MUST be the `gate.yml` jobs `gate` and `renders` (REC-9) with GitHub
  Actions as expected source. A fork workflow reporting a check of either
  name MUST NOT make a pull request mergeable without the code owner's
  approval (AC-9).

  For queue activation under DEC-14, the `gate`, `renders` and `pr-checks`
  (REV-5) required contexts MUST use the dedicated GitHub App as their
  sole expected source, for pull request heads and queue candidate SHAs
  alike. The live ruleset and `.github/ruleset.json` (or its replacement
  queue ruleset file) must replace `integration_id: 15368` for `gate` and
  `renders` with the App's integration ID and require `pr-checks` from
  that same App. A workflow reporting any of these names through GitHub
  Actions MUST NOT satisfy an App requirement, even if it runs within
  this repository on a queue candidate. AC-17 must pass before activation.

  Under `pull_request_target` a fork could not report such a check in this
  repository at all, and a maintainer's approval left the pull request
  `BLOCKED` (AC-9 on #9). Under `pull_request`, a run a maintainer
  approved can report one from an edited workflow, and only the code owner
  review of `.github/` holds the pull request (REV-1).

  `renders` runs only when the gate job hands over a recipe's compile.
  Otherwise it is skipped, which counts as passed, and the gate job
  decides alone.

  - Test: manual: AC-9 run on #9 (2026-10-08) (partial: not repeated for
    `renders`, not repeated for `pull_request`); queue activation: AC-17
  - Since: #8; `renders`: #389; `pull_request`: this change; queue activation: not implemented

- GI-6a: Every download of a tool in `.github/` MUST be tried again when it
  fails, up to three more times with `curl` and up to two more with
  `gh release download`.

  One failed request to a release server used to stop the gate or a release
  run. `curl` retries with `--retry 3 --retry-all-errors`. `gh` has no such
  option, so a loop on the same line runs it again after 5 seconds. When
  every try fails, the checksum on the next line (GI-6) stops the job.

  - Test: workflow job `workflow-lint` (`tests/workflow-policy`)
  - Since: #827

- GI-6b: A download of `sandbox/github_fetch.py` that fails MUST be tried
  up to two more times.

  The sandbox image build fetches its tools with this script, outside the
  reach of GI-6a. On 2026-12-25 one HTTP 503 from GitHub failed a release
  run. The Dockerfile's checksum still decides what is accepted.

  - Test: `sandbox/test_github_fetch.py` (`Fetch.test_failed_download_is_tried_again`)
  - Since: #852

- GI-6: Every third-party action MUST be pinned by full commit SHA and every
  downloaded tool binary by sha256 or by the digest of the image it is
  copied from. A download from GitHub MUST carry the job's `GITHUB_TOKEN`.

  `tests/workflow-policy` checks that every `uses:` other than `./` and
  `$/` ends in a 40-character SHA, that every `curl` and
  `gh release download` in `.github/` is followed by a `sha256sum -c` or
  `sha512sum -c`, and that every `ADD` from a URL in `sandbox/Dockerfile`
  carries `--checksum`.

  GitHub rate-limits anonymous requests more tightly. On 2026-11-08, during
  its timeouts for unauthenticated users, anonymous downloads failed the
  release runs 42468824183, with HTTP 504 for gitleaks and oras, and
  42475340173, where the three `ADD`s from github.com in
  `sandbox/Dockerfile` all received the same wrong file in place of their
  assets.

  github.com ignores a token on a release download URL. The actions and
  workflows therefore take release assets through the REST API with
  `gh release download` and `GH_TOKEN` set to `github.token` on the step.
  `catalog/build` sends the token as a Bearer header for the recipe files
  it reads from raw.githubusercontent.com. No job needs a new permission
  for it.

  `ADD` cannot send the token. BuildKit reads `HTTP_AUTH_TOKEN_<host>`
  secrets from v0.23 on, the runners' Docker 28.0.4 ships an older one, and
  github.com would ignore the header. The build stage of
  `sandbox/Dockerfile` downloads its GitHub files with
  `sandbox/github_fetch.py` instead. When the build gets the secret
  `GH_TOKEN`, the script takes a release asset through the API and a
  raw.githubusercontent.com file with the token. Without the secret, as in
  a local `docker build`, it fetches the URL as it is. The secret is
  mounted for that one `RUN` and is not stored in a layer. Each download
  is followed by a `sha256sum -c` of the pin its `ADD --checksum` had, and
  every workflow that builds the image passes the secret.

  `tests/workflow-policy` also fails on a `curl` of a github.com URL in
  `.github/`, unless the line ends in `# GI-6: anonymous` and a reason, on
  an `ADD` from GitHub in `sandbox/Dockerfile`, on a `github_fetch.py`
  download without a `sha256sum -c` on the next line, and on a
  `docker build` or `docker buildx build` of the sandbox image in
  `.github/` or `release/` without the secret. The build rule matches
  lines that tag the image `kadet-hub/sandbox` with `-t` or `--tag`, or
  whose build context is the `sandbox` directory. Local builds and the
  untagged fallback in `sandbox/gopclntab/check` may stay anonymous, since
  the workflows pass the image they built with the secret.

  An organization with an IP allow list refuses the job's token from a
  runner address with HTTP 403, also for its public releases.
  aquasecurity has one (run 42483338507), so `setup-trivy` downloads trivy
  anonymously and marks the line. Should another publisher add an allow
  list, its download fails with that 403 until it gets the same mark.

  Still anonymous is every `git fetch` and `git ls-remote` against GitHub:
  check in `setup-check`, the entries' sources in the gate, the release
  jobs and the rescan, kadet-hub/recipes in `catalog/build` and the `git`
  dependencies of a consumer project in `consumer/run`. git sends
  credentials only when the server asks for them, which GitHub does not
  for a public repository. `catalog/build` reads the pull counts from the
  github.com package pages (CAT-23), which ignore a token like the release
  URLs do. The `https` dependencies of a consumer project are the
  consumer's own URLs. `sandbox/gitlab-ci.yml` runs on GitLab, where there
  is no GitHub token.

  - Test: workflow job `workflow-lint` (`tests/workflow-policy`, actionlint and zizmor, GI-11)
  - Since: #27; downloads with the job's token: #656

- GI-7: Any gate tool error, timeout or missing result MUST fail the gate. The
  gate job has a 30-minute timeout and the compile output a 50 MiB limit.
  - Test: none (partial: `gate/run` runs with `set -e`; job timeout in `gate.yml`)
  - Since: #8

- GI-8: Only the release workflow, triggered by a push or `workflow_dispatch`
  on `main` and bound to a `release` environment that admits only `main`, MAY
  hold `packages: write`, `id-token: write` and `attestations: write`; its
  Pages deploy job, bound to the `github-pages` environment, MAY hold
  `pages: write` and `id-token: write` (CAT-1). The Scorecard job MAY
  hold `id-token: write` (GI-12). Only the release workflow's
  `github-release` job, bound to the `release` environment, MAY hold
  `contents: write`, and that job MUST NOT check out or run repository
  code (PUB-12).
  - Test: workflow job `workflow-lint` (partial: GI-15 checks the
    environment binding and its branch policy; which workflow holds the
    permissions is reviewed)
  - Since: #13, #233, #249

- GI-9: `policy/entry.schema.json` MUST restrict `source.repo` to
  `^https://(github|gitlab)\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+\.git$`,
  `source.path` to `^[A-Za-z0-9._/-]+$` without `..`, `source.tag` to
  `^[A-Za-z0-9._-]+$` ending in a semver, and `source.sha` to 40 hex
  characters. `policy/manifest.schema.json` MUST restrict chart `repo` to
  `^(https|oci)://`, chart `name` to `^[a-z0-9][a-z0-9-]*$`, versions to
  semver, `sha256` to 64 hex characters, `fixtures` and `output_path` to
  relative paths without `..`, and globs to `[A-Za-z0-9._*/-]`.

  Workflows pass entry and manifest values to steps only through `env:` and
  quoted shell variables, never through `${{ }}`, end options with `--`
  before positional arguments, and build JSON with `jq --arg`. The release
  workflow validates both schemas again. `git check-ref-format` accepts tags
  such as `v1.0.0-$(id)`.

  - Test: `gate/test_check_entry.py::Entry.test_schema_rejects_injection_and_bad_sha` (partial: workflow review by hand)
  - Since: #8

- GI-10: No workflow MAY use `actions/cache` or the cache options of `setup-*`
  actions; gate tools come from images pinned by digest.

  Cache entries written by a `pull_request_target` run are read by `push`
  runs on `main`. `tests/workflow-policy` fails on `actions/cache` and on a
  `cache` or `cache-dependency-path` input anywhere in `.github/`.

  - Test: workflow job `workflow-lint`
  - Since: #27

- GI-11: zizmor and actionlint MUST pass on `.github/` for every pull request
  that changes it.

  The `workflows` workflow runs both, pinned by sha256, with GI-6 and GI-10
  on pull requests that change `.github/`, `sandbox/Dockerfile` or the
  policy script. actionlint 1.7.12 rejects the self-repository syntax `$/`,
  so that one message is ignored; zizmor's `self-repository` finding is
  suppressed where the workspace is the main checkout. The job is not a
  required check: REV-1 requires the gate only, and code owner review
  covers `.github/`.

  - Test: workflow job `workflow-lint`
  - Since: #27

- GI-12: OpenSSF Scorecard MUST run on every push to `main` and weekly,
  MUST publish its result to the Scorecard API and MUST upload its SARIF
  to code scanning.

  The published result feeds the badge in `README.md` and replaces the
  Scorecard team's own weekly scan of the repository. The `scorecard`
  workflow has `permissions: {}`; its one job holds `contents: read`,
  `actions: read`, `security-events: write` for the SARIF upload and
  `id-token: write`, with which the action proves to the API which
  workflow produced the result. That token names `scorecard.yml`, so it
  cannot pass the release identity check of PUB-3.

  The API accepts a result only from the default branch, from a workflow
  without `env` or `defaults` and without workflow-level write
  permissions, and from a job on a GitHub-hosted Ubuntu runner whose steps
  all use an action from the API's allowlist, which holds the three this
  job runs: `actions/checkout`, `ossf/scorecard-action` and
  `github/codeql-action/upload-sarif`. Otherwise the run fails.
  scorecard-action supports `push` and `schedule` and calls
  `workflow_dispatch` experimental, so the workflow has no manual trigger.

  - Test: workflow job `workflow-lint` (partial: pins and caches; zizmor
    audits the permissions); manual: the first run on `main` after the
    merge shows a score at the badge URL
  - Since: #233

- GI-13: CodeQL MUST analyze `python`, `actions` and `javascript-typescript`
  on every pull request,
  every push to `main` and weekly, and MUST upload its results to code
  scanning.

  Scorecard's SAST check (GI-12) scores the share of recent commits on
  `main` that a SAST tool checked, so the workflow has no `paths` filter.
  Fork pull requests run it only after a maintainer approves the run. The
  `codeql` workflow has `permissions: {}`; its one job holds
  `contents: read` and `security-events: write` for the upload, and all
  three languages are extracted without a build. `javascript-typescript`
  covers the catalog's `site.js`, which reads the `?tags=` query, and
  `theme.js`; the vendored `count.js` is scanned as well.

  On GitHub-hosted runners the CodeQL action keeps TRAP caches in the
  Actions cache by default, and so does overlay analysis, which GitHub
  enables by feature flag, for its base database. GI-10 rules both out:
  the init step sets `trap-caching: false` and
  `CODEQL_OVERLAY_DATABASE_MODE=none`. Dependency caching is off by
  default outside default setup.

  - Test: workflow job `workflow-lint` (partial: pins; zizmor audits the
    permissions); manual: the init step log of the pull request that
    introduced this shows both caches off
  - Since: #237, #239

- GI-14: The parsers that read submitter files in the gate, and the
  consumer's dependency check, MUST be fuzzed with atheris through
  ClusterFuzzLite on every pull request that changes them and weekly.

  Each target in `tests/fuzz/` passes the fuzzer's bytes to the code below
  as the file it names, and any exception that code does not catch is a
  finding:

  | Target | Code | Input |
  |---|---|---|
  | `fuzz_entry` | `check_entry.step_entry` | `generators/<name>.yaml` or `recipes/<name>.yaml`, new or a bump, from an owner, a stranger, a maintainer or Renovate |
  | `fuzz_manifest` | `check_entry.step_manifest`, `schema_diff.sources` | `kapitan-generator.yaml`, for a new entry and a bump |
  | `fuzz_plan` | `plan.dependencies`, `plan.check_index` | `kapitan inventory` output of the main and the fetch inventory (CON-4), including the tag before the digest |
  | `fuzz_documents` | `tag_check.kinds`, `schema_check.check`, `schema_diff.sources` | a compiled output file, as YAML and as JSON, and `schemas/sources.yaml` |
  | `fuzz_recipe` | `check_recipe.check` | a recipe's class file `init.yml` |
  | `fuzz_version` | `check_entry.quality` | a generator tree's `__init__.py`, which QA-1a parses with `ast` |

  The callers exit non-zero on an uncaught exception (GI-7, CON-1), so a
  finding prints a traceback in place of a finding or blocks a valid
  submission; it does not pass a check. `schema_diff.py` only loses its
  review lines.

  `apiserver_check.crd_files` is not fuzzed: importing it needs
  cryptography, which `.clusterfuzzlite/requirements.txt` does not
  install. `lint.lint_files` of kadet-hub/recipes' `check`, which REC-5
  runs on the recipe files, and the functions of `check` that REC-7, REC-8
  and REC-17 call are not fuzzed either: the fuzz build does not fetch them,
  and an exception they raise fails the gate.

  The `fuzz` workflow runs code-change mode for 300 seconds on pull
  requests that touch a target's inputs (CI-1) and batch mode for 1800
  seconds on Wednesdays; ClusterFuzzLite splits the time across the
  targets.

  On GitHub, ClusterFuzzLite keeps corpora, builds and coverage as
  `cifuzz-*` workflow artifacts. It downloads the first unexpired artifact
  of a name from the repository's artifact list and unpacks it without
  path checks. That list holds the artifacts of every run, fork pull
  requests included. GI-10 rules this out like a cache, so the job sets
  `NO_CLUSTERFUZZ_DEPLOYMENT=true`, which replaces the store with a no-op. Every run starts from the seeds in `tests/fuzz/seeds/`, and every
  reproducible crash fails it, including one the pull request did not
  introduce. Without the store ClusterFuzzLite calls no API and clones the
  public repository anonymously, so the workflow has `permissions: {}` and
  passes no token.

  The actions are pinned by commit (GI-6), but the images they run,
  `gcr.io/oss-fuzz-base/clusterfuzzlite-build-fuzzers:v1` and
  `clusterfuzzlite-run-fuzzers:v1`, are tags that Google rebuilds from
  `google/oss-fuzz`, and the commit does not pin them.
  `.clusterfuzzlite/Dockerfile` pins `base-builder-python` by digest. The job holds no token or secret
  and nothing reads its result, so a changed image can fail the job or hide
  a crash, nothing more.

  `base-builder-python` runs Python 3.11, the sandbox image 3.13. atheris
  3.0.0 is the newest release with a cp311 wheel; 3.1.0 has only cp312 to
  cp314 wheels and no sdist, and `renovate.json` holds it back.
  `.clusterfuzzlite/requirements.txt` is compiled with
  `sandbox/requirements.txt` as constraints, so the libraries are the
  gate's versions.

  Scorecard's Fuzzing check (GI-12) scores 10 when the default branch has
  `.clusterfuzzlite/Dockerfile` with a command, or Python is a prominent
  language and a `*.py` file has a line with `import atheris`; otherwise 0.

  - Test: workflow job `fuzz` (partial: a parser added without a target
    goes unnoticed); workflow job `workflow-lint` (pins and caches)
  - Since: #243, #244; recipe entries: #377; recipe files: #382; `__init__.py`: #388

- GI-15: A job that holds `contents`, `packages`, `id-token`,
  `attestations` or `pages` write, or reads a secret other than
  `GITHUB_TOKEN`, MUST name an environment whose deployment branch policy
  admits only the branch `main`, and MUST NOT be part of a
  `pull_request_target` workflow. The Scorecard job's `id-token: write` is
  exempt (GI-12).

  An environment gates jobs, not tokens: a workflow pushed to any branch
  can request every permission and read every repository secret (boundary
  5 in [marketplace.md](marketplace.md)). What the policy holds back is the
  environment's own secrets and its jobs on other refs. GitHub sends a job
  that names the environment to a runner only when `GITHUB_REF` matches
  the policy, and only such a job sees the environment's secrets. For
  `pull_request_target` GitHub evaluates the policy against the default
  branch since 2025-12-08, so there it admits every pull request.

  The other write permissions stay outside the rule: `discussions` (the
  catalog job), `issues` (the rescan issues job), `pull-requests` (the
  gate's comment job, GI-4) and `security-events` (CodeQL, Scorecard).
  None of them publishes; the comment and CodeQL jobs must run for pull
  requests; and an environment would not limit their token.

  `tests/workflow-policy` takes each job's permissions, or the workflow's
  when the job sets none, and its `secrets` references, and reads the
  deployment branch policies of every environment it names from the API.
  Anything but exactly the branch `main` fails, and so does a missing
  environment. An environment policy changed later in the settings goes
  unnoticed until the next pull request that changes `.github/`. The script
  exits 2 when `yq` or `jq` is missing or fails on a workflow file.

  - Test: workflow job `workflow-lint` (`tests/workflow-policy`); manual: with
    `yq` and `jq` off the `PATH` it exits 2
  - Since: #259; missing tools: #846

- GI-16: A lock under `sandbox/` or `scan/` MAY lift a dependency's
  version constraint only to reach a release that fixes a published
  advisory. The override goes into `overrides.txt` next to the lock, as a
  lower bound on the fixed release with a comment that names the upstream
  constraint, and its `uv pip compile` header names the file with
  `--override=`. The override is removed once upstream allows the fixed
  release.

  Kapitan 0.36.3 requires `cryptography<49`; the gate overrides it to
  50.0.0 or later (PYSEC-2026-3552, -3553, -3554; upstream PR
  kapicorp/kapitan#1632). semgrep 1.180.0 pins `mcp==1.29.0`; the scan
  overrides it to 1.30.0 or later and below 2 (GHSA-84m7-p3x7-pcfv).
  semgrep and guarddog pin `opentelemetry-api~=1.37.0`; the scan lifts the
  OpenTelemetry family together to 1.45.1 and 0.66b1
  (GHSA-xcq7-p3pf-p88h), because semgrep does not load the 1.37 exporters
  with api 1.45, and semgrep and guarddog report the same findings with
  both sets on the kubernetes generator. semgrep 1.183.0, and also the
  newest release 1.190.0, requires `wcmatch~=8.3`; the scan overrides it to
  13.0.0 or later and below 14 (GHSA-53pm-wgxf-c6qf, GHSA-5fhc-4v76-7q52),
  because semgrep matches the file names of the scanned tree with it.
  Kapitan uses cryptography only for the key pairs of its `rsa`,
  `rsapublic`, `ed25519` and `publickey` ref functions, and those
  generate and load keys with 50.0.2. semgrep imports `mcp` at startup
  but starts a server only for `semgrep mcp`, which the scan does not
  run.

  Both images install with `pip --no-deps`, so pip does not reject the
  lifted constraint. Renovate reruns the header command, override
  included (REG-7). Nothing tests the upstream packages
  against the overridden version beyond the gate's own selftests.

  - Test: workflow job `gate-selftest` (Kapitan renders and semgrep scans
    with the overridden versions); Scorecard's Vulnerabilities check
    (GI-12)
  - Since: #268, #334; `wcmatch`: #839, #844

## Review

The gate posts one comment: results, the krab result, REG-3 flags,
exceptions, capability changes, the output diff (SEC-13) and a compare link
from the previously approved SHA to the new one. The maintainer reviews the
code diff and the output diff, not only the verdict.

- REV-1: Rulesets on `main` MUST require a pull request with one approval
  from someone other than the last pusher, dismiss approvals on new pushes,
  require code owner review for `.github/`, `policy/`, `gate/`, `scan/` and
  `sandbox/`, require the gate checks (GI-5) on a branch up to date with
  `main` until queue activation under DEC-14, then on the verified queue
  candidate, and block force pushes and deletion. The organization
  MUST require two-factor authentication. The maintainer's own pull
  requests use the admin bypass (RISK-1). Renovate has a bypass in
  `pull_request` mode for REV-5. On queue activation this bypass MUST apply
  only to the review ruleset, leaving the queue and status-check ruleset
  enforced for Renovate. No other actor may have one.

  - Test: manual: `gh api repos/kadet-hub/registry/rulesets` matches `.github/ruleset.json`; queue activation: AC-17
  - Since: #10; `renders`: #389; no other bypass: #837; queue activation: not implemented

- REV-2: The gate MUST post the comment described above on every pull request
  that adds or changes an entry.

  The comment job keeps one comment per pull request and edits it on every
  run. It renders the gate's report in a code fence longer than any
  backtick run in the report, so text from the entry or the generator tree
  cannot add markup, links or mentions.

  - Test: none (partial: results, review and warning lines, the compare
    link, the krab result, SEC-12 matches, used exceptions and the output
    diff; capability changes are visible only through the SEC-12 lines)
  - Since: #12

- REV-3: Rulesets MUST restrict creating, updating and deleting branches
  other than `main` to the admin role, and branches under `renovate/` to
  Renovate and the admin role.

  Branches are pushed by the maintainer, by Renovate (`contents` and
  `workflows` write on every repository of the organization) and possibly
  by `kadet-hub-upstream`, whose selected repositories are not readable
  with a maintainer token. The two rulesets keep Renovate to its prefix
  and every other actor off all branches: another app, a future
  collaborator, a deploy key, a workflow token with `contents: write`.
  That protects the maintainer's own pull request branches, which merge
  through the admin bypass without a second person's review, from commits pushed
  by someone else.

  They do not stop Renovate or the maintainer from pushing a workflow to
  their own branches (RISK-9). A push ruleset restricting
  `.github/workflows/` would, but GitHub offers push rulesets only on the
  Team plan, for private and internal repositories. `main` keeps its own
  ruleset (REV-1).

  - Test: manual: `gh api repos/kadet-hub/registry/rulesets` matches `.github/ruleset-branches.json` and `.github/ruleset-renovate.json`
  - Since: #259

- REV-4: A pull request MUST NOT merge before `neat-bot` approved its
  head commit, also when it merges through the admin bypass. When
  `neat-bot` reports findings, each MUST be resolved before the merge: the
  author fixes it or answers in its thread, and `neat-bot` then approves
  the head commit. Renovate's own merges (REV-5) are the exception.

  `neat-bot` is an automated reviewer, not a person. Its review is either
  an approval or a comment review with one thread per finding, each
  starting with a category and a severity. It does not answer in threads,
  so an answer counts as agreed once `neat-bot` approves after it. A push,
  including an update from `main` (DEC-14), makes a new head commit that
  needs a new approval.

  The `request review` workflow requests `neat-bot` with the repository's
  own token when a pull request is opened, reopened or marked ready. It
  skips drafts, pull requests opened by bots, and pull requests from forks,
  whose token is read-only. For those, and after every push, the author or
  the maintainer requests the review by hand; on a fork after a look at the
  pull request. `neat-bot` works through a queue and comments its position
  while a request waits. The queue can lag by hours, and the merge waits
  for it.

  `neat-bot` has write access, so its approval counts toward the approval
  REV-1 requires. `.github/CODEOWNERS` names `neat-bot` next to the
  maintainer on every path, so its approval also counts as the code owner
  review, and a pull request by the maintainer no longer needs the admin
  bypass. Write access also lets it
  merge, approve workflow runs from forks and create tags and releases,
  and it reads untrusted pull request text. No ruleset enforces REV-4. The maintainer, and agents working
  under the maintainer's account, keep the admin bypass of REV-1 and use
  it only after the approval.

  - Test: manual: for a merged pull request `<n>`,
    `gh api repos/kadet-hub/registry/pulls/<n>/reviews --jq '[.[] | select(.user.login == "neat-bot" and .state == "APPROVED") | {commit_id, submitted_at}]'`
    lists the `head.sha` of `gh api repos/kadet-hub/registry/pulls/<n>`
    with a `submitted_at` before its `merged_at`; on a new pull request the
    `request review` run succeeds and `gh pr view <n> --json reviewRequests`
    lists `neat-bot`;
    `gh api repos/kadet-hub/registry/collaborators/neat-bot/permission`
    reports `write`; `.github/CODEOWNERS` names `@neat-bot` on every line
  - Since: #353; approval before the merge: #555; code owner: #756

- REV-5: Renovate MUST merge its own pull request once every check on it
  passed, unless the update is a major update, a digest update of a GitHub
  Action, or an entry bump (REG-7). None of these exceptions covers an entry
  bump to a new version of kadet-hub/generators or kadet-hub/recipes.

  Until queue activation under DEC-14, Renovate merges without GitHub's
  auto-merge (`platformAutomerge: false`),
  so it waits for every check, including the ones the ruleset does not
  require such as `sandbox-advisories`. It merges through its bypass of the
  `main` ruleset, which is in `pull_request` mode and allows no direct push.

  On queue activation, eligible Renovate automerges MUST use
  `platformAutomerge: true` and be subject to the queue and status-check
  ruleset. GitHub auto-merge waits for required checks, so the trusted App's
  required `pr-checks` check MUST verify that every applicable pull request
  check other than the App's own required checks has passed or been skipped
  as expected. The trusted workflow identifies expected checks from the
  base commit's workflow definitions and verifies their workflow identity,
  event, repository and exact pull request head through the GitHub API. It
  also checks any other reported checks on that head. A missing, pending,
  cancelled, unexpectedly skipped or
  failed check cannot produce a passing `pr-checks`. It rechecks the same
  pull request head when reporting on the queue candidate SHA. AC-17 must
  demonstrate that GitHub auto-merge enqueues with the retained review
  bypass and that Renovate cannot directly merge or push to `main`.

  A bump of a third party's entry publishes a new version nobody here has
  read, which DEC-3 leaves to a maintainer. In kadet-hub/generators and
  kadet-hub/recipes the change was approved in its own pull request. Only
  admins and, in kadet-hub/recipes, the app `kadet-hub-bot` can create a tag
  there. Their `release tags` rulesets block moving and deleting a tag and
  have no bypass. Whoever can create a tag there can therefore publish a
  version that passes the gate. A moved tag would appear as a new digest under
  the same version, and Renovate does not merge that.

  A digest update of an action under an unchanged version is a moved tag, the
  pattern of a hijacked action, and RISK-11 says it is not delayed. The three
  days of release age still apply to everything else that reports a release
  timestamp.

  - Test: manual: `renovate.json` `automerge` rules; `gh api repos/kadet-hub/registry/rulesets` lists Integration 2740 with `bypass_mode: pull_request` on `main`; `release tags` in `gh api repos/kadet-hub/recipes/rulesets` and `gh api repos/kadet-hub/generators/rulesets` has the rules `update` and `deletion` and no bypass; queue activation: AC-17
  - Since: #441; entry bumps from kadet-hub's own repositories: this change; queue activation: not implemented

- REV-6: README.md MUST say how changes are reviewed: that `neat-bot` is
  an automated reviewer whose approval and findings are handled before the
  merge (REV-4), that no second person reviews the maintainer's and
  agents' pull requests, that other pull requests also need the
  maintainer's approval (REV-1), and that Renovate merges its own updates
  without `neat-bot` (REV-5).

  - Test: none (documentation)
  - Since: #555
