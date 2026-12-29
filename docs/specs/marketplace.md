# Kapitan generator marketplace

Status: Approved
Code: `.pre-commit-config.yaml`, `.gitleaks.toml`, `ty.toml`, `generators/`, `recipes/`, `gate/`, `policy/`, `sandbox/`, `scan/`, `release/`, `consumer/`, `catalog/`, `tests/`, `docs/consumers.md`, `docs/authors.md`, `docs/incident.md`, `README.md`, `.github/`, `renovate.json`, `ruff.toml`
Verified against: main @ 970a5d4

## Problem

Kapitan generators are Python modules that `kapitan compile` imports and runs
with the rights of the compiling user: CI tokens, cloud credentials, the ref
backends that decrypt secrets. Their output is applied with the deployer's
rights. Sharing a generator today means pointing `kapitan.dependencies` at
someone's repository and trusting it. Nothing between the author's tag and the
consumer's compile looks for malicious code or output, and nothing records
whether a generator compiles on krab.

The marketplace is the public repository `kadet-hub/registry` with one entry
per generator. An entry is added by pull request; a gate defined on `main`
runs the security, compile and quality checks; a maintainer reviews and
merges; the release workflow republishes the checked tree as an attested OCI
artifact. Consumers fetch by digest, verify, and compile in the marketplace's
sandbox.

## Threat model

Attackers: a hostile submitter, a hostile later maintainer of a benign
generator, a hostile chart repository, a pull request against the
marketplace's own CI, an attacker between registry and consumer, a
compromised marketplace maintainer account, a compromised action, tool or
Python dependency that a bump pull request brings in, a compromised
upstream source of schemas and CRDs, and a compromised GitHub App
(Renovate, `kadet-hub-upstream`) that can push branches.

The design does not claim to be uncompromisable. It aims at three properties:
no single bypassed check ships malicious code, damage at the consumer is
bounded, and a bad version is revoked quickly.

Trust boundaries, from outside in:

1. Pull request content is data. The gate reads one entry file and never runs
   anything from the pull request (GI-1, GI-2).
2. Generator code runs only inside the sandbox (SEC-9). Every other runtime
   check is detection.
3. Gate checks see only what the fixtures trigger. Static rules are review
   aids, not a boundary: a kadet generator can reach `os` through modules it
   legitimately imports. At the consumer only the consumer sandbox (CON-1)
   bounds such code (RISK-2, RISK-3).
4. Publishing credentials exist only in the release workflow on `main` (GI-8).
   Consumers trust a digest only together with that workflow's attestation
   (PUB-3, CON-2).
5. The `release` environment gates jobs, not tokens. A workflow pushed to
   any branch of `registry` can request `packages: write`,
   `id-token: write` and `attestations: write`; GitHub caps the
   `permissions` key only for pull requests from forks. Its attestations
   name its own file and branch and fail the identity check of PUB-3 and
   CON-2, so the signing identity stays bound to `release.yml` on `main`;
   GHCR tags do not (RISK-5, RISK-9). An environment does keep its own
   secrets from such a workflow (GI-15).

Generator files are parsed outside gVisor by the static scanners
(gitleaks, semgrep, ruff, GuardDog), git and yq on the runner host, in the
gate and in the release build job. A bug in one of them yields the runner,
not the signing identity: the gate job holds read permissions only and no
cache, and the sign job checks the artifact's tree against its own fetch
(PUB-1). The other fields of `meta.json` and the output diff are claims of
the build job (RISK-10).

## Decisions

- DEC-1: The marketplace republishes vetted artifacts, so consumers fetch the
  bytes the gate scanned rather than a third-party repository.
- DEC-2: Anyone can register a generator.
- DEC-3: Every new entry needs a maintainer's approval, and so does every
  version bump of a third party's entry. A version bump from kadet-hub/generators
  or kadet-hub/recipes merges once every check passed, because the change was
  reviewed there before it was merged and tagged (decided on 2026-12-22).
  Renovate merges its other pull requests itself as well, except major updates
  and moved tags of entries and actions (REV-5).
- DEC-4: Kapitan compile is a release gate. The krab result is recorded only,
  until krab has a non-prerelease 2.x version. Security findings under krab
  fail the gate regardless (CMP-4).
- DEC-5: No marketplace CLI or runtime library. Registration is an entry
  file plus a manifest, consumption a standard `kapitan.dependencies` OCI
  entry, the index a generated JSON file. The consumer sandbox (DEC-11)
  reuses the gate's sandbox image. The only web UI is the static catalog at
  `https://kadet-hub.org`, generated from the index (Catalog). Accounts, a
  backend and ratings of its own stay out of scope; the only rating is a
  👍 count read from GitHub Discussions (CAT-20).
- DEC-6: The author's own test suite is not run; fixture compiles in the
  sandbox exercise the generator instead.
- DEC-7: The marketplace lives in the GitHub organization `kadet-hub`. Gate
  jobs that touch submitted code run on GitHub-hosted runners only.
- DEC-8: Artifacts are attested keyless with GitHub artifact attestations
  (Sigstore public-good).
- DEC-9: A generator may run external programs only if the manifest declares
  them (`binaries:`) and `policy/binaries.txt` allows each binary with its
  subcommand. The declaration is enforced on the syscall trace (SEC-10).
- DEC-10: Version 1 accepts no Python dependencies beyond Kapitan's own
  runtime dependencies and its `omegaconf` and `reclass-rs` extras.
- DEC-11: The marketplace ships a consumer sandbox: a container image and
  reusable CI definitions that fetch and verify, then compile without network
  and without credentials.
- DEC-12: Output is policy-checked with conftest, which parses YAML, HCL2 and
  Dockerfiles.
- DEC-13: The marketplace starts with one maintainer (RISK-1) and without
  first-party entries; the gate is validated with the samples in
  `tests/samples/`.
- DEC-14: Changes merge only after the gate has checked them against the
  current policy on `main`. Until AC-17 passes, pull requests must be up to
  date with `main` and the merge queue remains disabled. Authors update
  their own branches; a maintainer who updates a branch becomes the last
  pusher and cannot approve it (REV-1).

  Proposed queue design, pending AC-17: `pull_request` and `merge_group`
  events start a signal workflow. A `workflow_run` workflow on `main`
  independently identifies the pull request or live queue candidate and
  its author through the GitHub API, including `MergeQueueEntry` for the
  queue. It verifies that the candidate's tree contains exactly that pull
  request's changes against the current base. It runs the gate and renders
  checks using scripts, policy and actions from the verified base commit
  (GI-1, GI-3). Queue content is data, including any workflow files.
  A missing, ambiguous or superseded candidate fails the check. The initial
  queue sets `max_entries_to_build` and `max_entries_to_merge` to one, with
  `ALLGREEN` grouping, so the existing single-entry gate can
  validate each pull request against its own current base.

  A dedicated GitHub App reports the trusted check results for both pull
  request and queue commits. The required `gate`, `renders` and `pr-checks`
  contexts use the App as their sole expected source (GI-5, REV-5). The App
  has only check-writing and the read permissions it needs. Its credential
  stays in a `main`-only environment
  (GI-15), in a reporting job separate from the gate jobs. The trusted
  workflow consumes neither artifacts nor conclusions from the signal
  workflow. This prevents a queued workflow from supplying its own passing
  verdict. The gate and renders results bind to the exact candidate SHA.

  After AC-17 passes, a separate queue and status-check ruleset may replace
  the strict up-to-date check. Renovate must have no bypass of that ruleset.
  Its review bypass stays limited to the review ruleset,
  and REV-4 and REV-5 continue to govern which pull requests may merge.
  At queue activation, eligible Renovate automerges switch to
  `platformAutomerge: true`, so GitHub auto-merge enqueues them
  ([Renovate merge queue documentation](https://docs.renovatebot.com/key-concepts/automerge/#github-merge-queue)).
  GitHub waits for required checks, so the App's required `pr-checks`
  result must enforce REV-5's all-checks requirement before enqueue and
  again on the queue candidate. AC-17 must demonstrate enqueueing with
  the existing review bypass. The bypass remains in `pull_request` mode
  and allows no direct push to `main`.

  GitHub permits organization-owned public repositories to use the queue;
  private repositories require Enterprise Cloud ([GitHub merge queue documentation](https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)).
  On 2026-12-29, creating and reading rulesets in a private test repository
  on the organization's Free plan returned `FORBIDDEN` despite repository
  admin access. The queue could not be exercised there. Validation requires
  an eligible, non-publishing test repository before any live rule change.
- DEC-15: The marketplace lists no generator that renders a chart named in
  the consumer's inventory. SEC-8 pins and scans only the charts a manifest
  declares, so the gate cannot vouch for a chart it never fetched, and the
  generator would mostly rename the chart's values. `docs/authors.md` shows
  instead how to render a pinned chart with the `helm` input and patch the
  output in a kadet step of the consumer's own project (#104).
- DEC-17 to DEC-23, DEC-28: recipes from kadet-hub/recipes only are
  registered, gated and published here, under their own names and package
  path, and a recipe's commit pins the recipes it includes
  ([recipes.md](recipes.md)).
- DEC-24 to DEC-27: kadet-hub/kapitan builds `next` from open upstream
  PRs with the workflow of kapicorp/kapitan#1637
  ([kapitan-next.md](kapitan-next.md)).
- DEC-49 and DEC-50: kadet-hub/krab builds `next` the same way, with a
  workflow and Dockerfile of its own and the App of kadet-hub/kapitan
  ([krab-next.md](krab-next.md)).
- DEC-31 to DEC-36: two composite actions compile a consumer pull
  request's base and merge commit through the consumer flow and post the
  diff of `compiled/` as one comment, from a `workflow_run` job that runs
  nothing from the pull request ([compile-diff.md](compile-diff.md)).
- DEC-45: the consumer workflow takes the recipes a pinned recipe
  includes from the index, and accepts a pin of an included recipe only
  at the digest the including record lists ([consumers.md](consumers.md)).
- DEC-51: No lawyer reviews the legal texts. The operator accepts the
  questions the specs leave open as residual risk: whether listing
  reviewed code counts as adopting it, whether the DSA applies to an
  unpaid service, whether the operator controls GitHub Pages' access
  logs, whether § 5 DDG requires an imprint, whether a c/o address
  suffices for it, and whether a reference to sources hosted
  elsewhere satisfies GPLv2 for a mirrored image (RISK-15). Decided 2026-11-21, formerly OQ-1.
- DEC-52: The code of the registry stays under Apache-2.0. The name
  "kadet-hub", the mark and the drawings of the site, the start page's
  scene and the inner pages' drawings, are excluded from it: all
  rights reserved, their use allowed only to refer to kadet-hub. A file
  `NOTICE` says so, and the site's footer and imprint point to it
  ([catalog-visual-identity.md](catalog-visual-identity.md), CAT-78 to CAT-78c). Decided 2026-11-22
  without legal review (DEC-51).
- DEC-53: `gate` and `seo-gate` run on `pull_request` and check out
  the base commit; the gate's comment runs on `workflow_run`. GitHub
  enforces a default policy that blocks `pull_request_target` in public
  repositories since 2026-12-02, and every run of both workflows ended in
  `startup_failure` from 2026-12-04, which blocked every merge. The
  integrity of the gate's result now rests on the code owner review of
  `.github/` (REV-1, GI-5, AC-9), and a fork's gate waits for a
  maintainer's approval of its runs ([gate-integrity.md](gate-integrity.md), Gate integrity).
  An Actions event policy that allows `pull_request_target` for this
  repository would keep the previous design without a code change; it was
  not chosen. Decided 2026-12-05.

## Area specs

Requirements live in the spec of their area; IDs are unchanged by the split.

| Spec | Sections | IDs |
|---|---|---|
| [registration.md](registration.md) | Registration | REG |
| [gate-integrity.md](gate-integrity.md) | Gate, gate integrity and review: which code and permissions the gate runs with, who may change what, and how a pull request is reviewed and merged | GI, REV |
| [gate-scans.md](gate-scans.md) | Gate, static checks, dependencies and rescans: the scanners that read a generator tree without running it, its binaries and charts, and the daily rescan of published versions | SEC |
| [gate-sandbox.md](gate-sandbox.md) | Gate, sandbox and compile: the gVisor sandbox and its image, what its trace and output may show, and the compiles with Kapitan and krab | CMP, SEC |
| [gate-quality.md](gate-quality.md) | Gate, quality: what a generator must bring (license, tests, README, tags) and the checks of its output against schemas and a kube-apiserver | QA |
| [publishing.md](publishing.md) | Publishing; Incident response | INC, PUB |
| [consumers.md](consumers.md) | Consumers | CON |
| [catalog-site.md](catalog-site.md) | Catalog, site, build and data: how the site is built from the index and deployed, its URLs, its CSP, the page counter, tags and glossary, `llms.txt` and the Markdown variants, and the links of the footer | CAT |
| [catalog-titles.md](catalog-titles.md) | Catalog, titles and search queries: titles, descriptions and headings, the search queries a page is written for, and IndexNow | CAT |
| [catalog-checks.md](catalog-checks.md) | Catalog, dates and checks of the built site: the dates of a page, and what every built page must pass: links, sitemap, structured data, headings, loaded files | CAT |
| [catalog-generators.md](catalog-generators.md) | Catalog, generators and compatibility: the card and the page of a generator, its versions, and which version fits which upstream release | CAT |
| [catalog-overviews.md](catalog-overviews.md) | Catalog, kinds, tags, requests, statistics and image reports: the pages that list something over all generators and recipes: `/kinds/`, `/tags/`, `/wanted/`, `/stats/`, `/security/` | CAT, DEC-30 |
| [catalog-recipes.md](catalog-recipes.md) | Catalog, recipe pages: `/recipes/`, the page of a recipe and its source, and the fields of `catalog.json` for recipes | CAT, AC-47 |
| [catalog-guides.md](catalog-guides.md) | Catalog, guides and quickstart: the quickstart, the guides and their diagrams | CAT |
| [catalog-blog.md](catalog-blog.md) | Catalog, blog and stacks: blog posts, their dates, sharing and cards, and the posts that put several recipes together | CAT |
| [catalog-visual-identity.md](catalog-visual-identity.md) | Catalog, visual identity: colours, fonts, the mark, the licence of the name, navigation and code panels | CAT |
| [catalog-page-types.md](catalog-page-types.md) | Catalog, page types and layout: the head band and spot drawings per page type, and width, wrapping, contrast and target size on every page | CAT, AC-50 |
| [catalog-start-page.md](catalog-start-page.md) | Catalog, start page: the order of the start page, its search, and the live edit | CAT |
| [catalog-harbour-figure.md](catalog-harbour-figure.md) | Catalog, harbour figure: the five stations of the start page, their play-through and the drawn scene | CAT |
| [legal.md](legal.md) | Legal | LEG |
| [recipes.md](recipes.md) | Recipes: registration, gate, artifact and index | REC |
| [kapitan-next.md](kapitan-next.md) | The kadet-hub/kapitan `next` build and its image | NXT |
| [krab-next.md](krab-next.md) | The kadet-hub/krab `next` build and its image | KNX |
| [compile-diff.md](compile-diff.md) | Compile diff of consumer pull requests | CD |
| [playground.md](playground.md) | The Kapitan playground in the browser | PG |

An area that is split by topic keeps its old file, which names the parts. An ID
is defined once, so a search finds its file:

    grep -n '^- SEC-12:' docs/specs/*.md

Plain `git blame` stops at the split, this one does not:

    git blame -C --minimal docs/specs/<file>

## Verification

A pull request runs only the test jobs whose inputs it changes. Before
this, any change under `catalog/` or `release/` started the gate and
consumer selftests, 16 to 27 minutes of gVisor runs for checks that
cover none of the changed files.

- CI-1: Each pull request test job MUST run exactly when the change
  touches one of its inputs below, and MUST NOT run otherwise.

  The exceptions run on every pull request: `gate` (GI-1), `seo-guard`
  (CI-5), `seo-gate` (CI-5a) and `secret-scan` (CI-10). This says nothing
  about which checks block a merge. The ruleset requires `gate` and
  `renders` only.

  The inputs are the job's own files plus every file outside them that
  its scripts call or read, taken from the scripts themselves. A script
  that starts using another area's file MUST add it here and to the
  workflow's `paths` in the same pull request. Each job is its own
  workflow, because `paths` filters whole workflows; none of them is a
  required check, so a skipped workflow blocks no merge.

  | Job | Workflow | Inputs |
  |---|---|---|
  | `gate-selftest` | `selftest.yml` | `sandbox/`, `scan/`, `gate/`, `policy/`, `consumer/unpack.py`, `tests/selftest`, `tests/samples/`, actions `setup-gate`, `setup-check`, `setup-gvisor`, `setup-kind` |
  | `consumer-selftest` | `consumer-selftest.yml` | `consumer/`, `sandbox/`, `gate/fetch_tree.py`, `policy/output/`, `policy/binaries.txt`, `tests/consumer-selftest`, `tests/consumers/`, actions `setup-gvisor`, `compile-diff` (CD-2) |
  | `catalog-tests` | `catalog-tests.yml` | `catalog/`, `policy/tags.yaml`, `docs/consumers.md` (CAT-34d), `README.md` (LEG-4, CAT-56), `NOTICE` (CAT-78), `docs/specs/harbour/` (CAT-69g), `docs/specs/catalog-titles.md` (CAT-11f), action `setup-hugo` |
  | `release-tests` | `release-tests.yml` | `release/` |
  | `workflow-lint` | `workflows.yml` | `.github/`, `sandbox/Dockerfile`, `tests/workflow-policy` |
  | `checksum-pins` | `checksum-pins.yml` | `sandbox/Dockerfile`, `sandbox/gitlab-ci.yml`, `tests/checksum-pins`, actions `setup-gvisor`, `setup-kind`; pull requests from `renovate/` branches only (REG-7) |
  | `sandbox-advisories` | `sandbox-advisories.yml` | `sandbox/`, action `setup-trivy`; also weekly (SEC-18) |
  | `fuzz` | `fuzz.yml` | `.clusterfuzzlite/`, `tests/fuzz/`, `gate/check_entry.py`, `gate/schema_diff.py`, `consumer/plan.py`, `sandbox/schema_check.py`, `sandbox/tag_check.py`, `sandbox/tf_schema.py`, `policy/` (GI-14) |
  | `playground` | `playground.yml` | `catalog/playground/`, `catalog/site/static/playground/`, the page in Chrome: `catalog/site/content/playground.md`, layouts `playground.html` and `baseof.html` with its partials `seo.html` and `icons.html`, `catalog/site/static/style.css`, `site.js` and `theme.js`, `catalog/site/hugo.toml`; `catalog/test_catalog.py` (the `Playground` tests and the site build they run), `catalog/build`, `sandbox/Dockerfile`, `sandbox/requirements.in`, `sandbox/requirements.txt`, actions `setup-hugo`, `setup-oras`; also daily (PG-14) |
  | `try` | `try.yml` | `demo/`, `catalog/site/layouts/try.html` and its partial `snippet.html`, `catalog/site/content/try.md`, `catalog/build`, actions `setup-hugo`, `setup-kind`; also daily (CAT-85c) |
  | `specs` | `specs.yml` | the Markdown files directly in `docs/specs/` (CI-7) |
  | `secret-scan` | `secret-scan.yml` | every pull request, because any file can hold a secret (CI-10) |
  | `lock-freshness` | `lock-freshness.yml` | every `requirements.in`, `requirements.txt` and `overrides.txt` (CI-8) |
  | `code-lint` | `code-lint.yml` | every pull request that changes a file other than Markdown and the entries `generators/*.yaml` and `recipes/*.yaml`, because the Python files and shell scripts it checks share no directory (CI-3) |

  Every workflow also lists its own file. `workflow_dispatch` runs a job
  regardless of the change.

  - Test: manual: the checks of the pull request that introduced this
  - Since: #58, #243, #389; `playground`: this change; `try`: #796

- CI-2: A push to `main` MUST NOT start the release workflow when it
  changes only files that no release job reads: `docs/`, `tests/`,
  `README.md`, `CONTRIBUTING.md`, `SECURITY.md` and `TERMS.md` at the
  repository root, `renovate.json`, `ruff.toml`, `ty.toml`,
  `.gitleaks.toml`, `.pre-commit-config.yaml`, `secret-scan.yml`, issue and pull
  request templates, `CODEOWNERS`, the rulesets `.github/ruleset*.json`,
  the test-only workflows of CI-1, CI-5 and CI-5a, the `scorecard`, `codeql` and `fuzz`
  workflows and `.clusterfuzzlite/` (GI-12 to GI-14).

  This list ignores paths instead of listing them, so a new file a release
  job reads still triggers a release; the daily scheduled run (CAT-20)
  catches up on anything a skipped push left out. `CHANGELOG.md` is not
  on the list: the index job reads it for the release notes (CON-10).

  - Test: manual: the release run after the merge of the pull request that introduced this
  - Since: #58, #237, #243; `checksum-pins.yml` and `playground.yml`: #689; `seo-guard.yml`: #735; root Markdown files by name: #723; `seo-gate.yml`: this change; `try.yml`: #796; `lock-freshness.yml`: #847; secret scan, hook and type check files: #852

- CI-3: The `code-lint` job MUST run ruff with its default rules on every
  Python file and shellcheck on every shell script of the registry, on
  every pull request that changes a file other than Markdown files and the
  entries `generators/*.yaml` and `recipes/*.yaml`, and MUST fail on any
  finding.

  Neither tool reads a Markdown file or an entry. A pull request that
  changes only those skips the workflow through `paths-ignore`. Of the 200
  pull requests merged from 2026-11-04 to 2026-11-13, 145 were such, most
  of them registrations. `code-lint` is no required check, so the skip
  blocks no merge.

  A finding is fixed, or silenced for one line or one file with its reason
  next to it: a `# noqa` or `# shellcheck disable` comment, or a
  `per-file-ignores` entry in `ruff.toml`. The gate samples in
  `tests/samples/` keep the code the gate has to find, so `ruff.toml`
  excludes the syntax-error sample and ignores the planted findings of the
  other samples per file. Shell scripts are the tracked files named `*.sh`
  or starting with a `sh`, `bash` or `dash` shebang. Generators are checked
  by QA-3 with `policy/ruff.toml`, which the gate passes with `--config`, so
  `ruff.toml` does not reach them.

  - Test: workflow job `code-lint`; manual: a pull request with an unused import fails it;
    manual: a pull request that changes only Markdown starts no `code-lint` run
  - Since: #553; `paths-ignore`: this change

- CI-4: A newer commit of a pull request MUST cancel the run that an older
  commit of the same pull request started in each workflow that runs on
  the commits of a pull request. Runs on any other event MUST NOT be
  cancelled.

  Each of these workflows sets `concurrency` to the group
  `<workflow>-<pull request number>` with `cancel-in-progress: true`. A run
  on another event takes its run ID as the group, so it shares the group
  with no other run. `gate.yml` already did this for `pull_request_target`.
  Before, a superseded `gate-selftest` ran its 35 to 45 minutes to the end.

  - Test: manual: on the pull request that introduced this, the second
    commit cancelled the runs of the first
  - Since: this change; `sandbox-advisories.yml`: not implemented. A change
    to that file runs the job, which fails on `main` on the glibc packages of
    the sandbox image's Debian base (SEC-18)

- CI-5: The `seo-guard` job MUST run on every pull request, build the
  fixture site of the pull request (CAT-11d) and check it with
  `catalog/seo_check.py` and `catalog/seo_rules.json` as the pull
  request's base commit has them, then with the pull request's own pair. It MUST also run the changed-page
  check of CAT-83a, `catalog/lastmod_check.py` with the rules, in the
  same order, over the full history it checks out. While the base commit
  has no `catalog/lastmod_check.py`, only the pull request's own runs.

  The rules protect content as well as markup: the answer-first guides
  (CAT-11p), the selected guides of the start page (CAT-67k) and the
  primary queries of pages (CAT-11v). A pull request that changed a page
  and the rule protecting it would pass a check that reads its own rules.
  The job takes both files with `git show` from
  `github.event.pull_request.base.sha`, so a pull request is checked with
  the rules that are merged. Loosening a rule takes two pull requests,
  each reviewed on its own. The first changes only the rule and passes,
  because the site still meets the old one. The second changes the
  content and is checked against the merged rule. The run with the pull
  request's own pair checks the rules it adds.

  The job itself does not become a required check, because of the third
  limit below. `seo-gate` reports its result as one (CI-5a). Four limits
  remain.

  - The job runs the workflow file of the pull request, as every
    `pull_request` workflow does. A pull request that edits
    `.github/workflows/seo-guard.yml` runs its edited version. `seo-gate`
    fails it (CI-5a), and the code owner review of `.github/` covers it
    (REV-1). A non-maintainer pull request that changes it fails `gate`
    (GI-2).
    `pull_request_target` would take the workflow from the base branch,
    but it would build the pull request's content with a token that can
    write, which GI-1 rules out.
  - The pull request builds the site, so it controls the build and the
    fixture. A rule that names a page fails when the build stops writing
    that page. A rule for every page passes on whatever pages are left.
  - The repository requires approval for workflow runs of all outside
    contributors (`all_external_contributors`, read with `gh api
    repos/kadet-hub/registry/actions/permissions/fork-pr-contributor-approval`
    on 2026-11-29). Before DEC-53 maintainers did not approve runs from
    forks. As a required check, `seo-guard` would have held every fork
    pull request, registrations included, until a maintainer approved the
    run. None of the 200 newest pull requests came from a fork
    (2026-11-29).
  - Until `catalog/seo_rules.json` is on the base branch, the base
    commit's checker keeps its rules in its code. The job then runs that
    checker and says so in a notice. That checker reads only its first
    argument, so `--fixture` does not reach it, and it passes the fixture
    build, as `catalog-tests` ran it.

  - Test: workflow job `seo-guard` on #735 (the base checker of `main`)
    and on #736, stacked on it (the base pair of #735); manual: locally, a change that removes
    the first code block of `cert-manager-helm-chart-patches` and its
    `answer_first` entry passed with its own pair and failed with the
    base pair
  - Since: #735

- CI-5a: The `seo-gate` job MUST pass a pull request that changes only
  entries (`generators/*.yaml`, `recipes/*.yaml`). It MUST pass any
  other pull request only once the newest run of
  `.github/workflows/seo-guard.yml` for the pull request's head commit
  has succeeded, and MUST fail one that changes that file.

  `seo-gate` is the check that can make CI-5 required without holding
  fork registrations on `seo-guard`. It runs as a `pull_request`
  workflow and checks out `pull_request.base.sha`, so
  `gate/seo_gate.py` comes from the base commit, as the gate's scripts do
  (DEC-53). A change to its workflow file is a change to `.github/`
  (REV-1). On a fork it waits for the same approval as `gate`. It runs
  nothing from the pull request and reads the pull request, its files and
  the workflow runs through the API with `contents`, `pull-requests`
  and `actions` read. A
  `workflow_run` workflow would start only after `seo-guard` ran, which
  never happens on a fork, and its check run would belong to the head of
  `main`, not to the pull request.

  Entries pass at once. The fixture build takes its index from
  `catalog/test_catalog.py` and reads no entry, so `seo-guard` would give
  a registration the result of its base commit. A renamed file counts
  with its old and its new path.

  For any other change the job reads the runs of `seo-guard.yml` for the
  head commit. A run counts only with the event `pull_request`, the path
  `.github/workflows/seo-guard.yml` and the pull request's branch in
  `kadet-hub/registry` as its head. A workflow or check run named
  `seo-guard` that a pull request adds does not count, and neither does
  a run on another event, of another branch or of a fork. The newest
  counting run decides with its latest attempt. While it is queued or
  running, the job reads it again every 30 seconds. After 20 minutes it
  fails, and is re-run once `seo-guard` has finished. The 43 completed
  `seo-guard` runs up to 2026-11-30 took 12 to 105 seconds from creation
  to their end. Every conclusion other than `success` fails, `cancelled`
  and `action_required` included. A re-run of `seo-guard` does not
  start `seo-gate`, so `seo-gate` is re-run by hand after it.

  A failed API read never passes the check. A network error or HTTP 408,
  429 or 5xx is read again after 5 and then 10 seconds, and the third
  failure in a row fails the check. Any other HTTP error, 401, 403 and
  404 included, fails it at once; so does GitHub's rate limit, which
  answers 403. Every failure ends in one `::error::CI-5a:` line that
  names the read and the HTTP status, without the response body and
  without a traceback.

  A change to `.github/workflows/seo-guard.yml` fails, a rename or
  deletion included, because `seo-guard` then ran the pull request's
  version (CI-5). The maintainer reviews it as code owner of `.github/`
  (REV-1), reads the `seo-guard` run of the head commit, and merges
  through the admin bypass after `neat-bot` approved (REV-4). An update
  of an action that `seo-guard.yml` pins, such as `actions/checkout`,
  therefore waits for the maintainer instead of Renovate's own merge
  (REV-5). A change to `seo-gate.yml` or `gate/seo_gate.py` takes effect
  only after its merge, and code owner review covers it.

  A fork pull request that changes more than entries fails at once,
  because its `seo-guard` run waits for an approval (CI-5) and GI-2 fails
  it in the gate anyway. The job reads the file list before the
  pull request, and fails when the head has moved on from its commit or
  the list is shorter than the pull request's `changed_files`. The API
  lists at most 3,000 files. A new push cancels the run for the older
  commit (CI-4). A change of the base branch starts neither workflow
  again; a push, or closing and reopening, does.

  To make it required, the `main` ruleset and `.github/ruleset.json`
  get `{"context": "seo-gate", "integration_id": 15368}` next to `gate`
  and `renders` (GI-5, REV-1), in a change outside the pull request that
  adds the job. Three limits remain.

  - `seo-gate` is as strong as the `seo-guard` run it reads. That run
    executes the pull request's build and `setup-hugo` before the base
    commit's checker on the same runner, and that code can change what
    the later steps run, through `$GITHUB_PATH` or the runner's
    passwordless `sudo`. Only pull requests from branches of
    `kadet-hub/registry` get a `seo-guard` run, and only the admin role
    and Renovate push those (REV-3).
  - A run does not name its base branch. A run of a second pull request
    from the same branch and commit into a base whose `seo-guard.yml`
    differs would count. That base branch also takes a push to
    `kadet-hub/registry`.
  - A workflow on a branch of `kadet-hub/registry` can report a check
    run named `seo-gate` from GitHub Actions on the same commit, as it
    can for `gate` (GI-5; AC-9 tested a fork only). GitHub documents
    that required checks evaluate the latest check suite of each
    workflow. Whether a passing check of another workflow satisfies the
    requirement while `seo-gate` fails is not documented and not tested.
    A fork can report one only from runs a maintainer approved, and only
    by changing `.github/`, which needs code owner review (REV-1, GI-5). A
    check from a GitHub App of the registry's own, whose key only a job
    on `main` holds, would close this. The registry has no such App.

  - Test: `gate/test_seo_gate.py`, run by workflow job `gate-selftest`;
    manual: `gate/seo_gate.py` run locally against #743 (an entry:
    passed), #729 (a blog post: passed on its `seo-guard` run) and #735
    (adds `seo-guard.yml`: failed)
  - Since: this change; the ruleset entry: not implemented

- AC-1 (SEC-1 to SEC-6): planted samples, one per rule, fail the gate:
  hardcoded token, also with `# gitleaks:allow`, base64-decoded `exec`,
  `exec` under `tests/` and in a file above 1,000,000 bytes, `# nosemgrep`,
  `import _posixsubprocess`, `from kapitan.inputs.kadet import cached`,
  `from jinja2.sandbox import Environment`, `jinja2.Template` rendering
  `{{ cycler.__init__.__globals__ }}`, `yaml.load` with `UnsafeLoader`,
  `os.system`, `subprocess` without a declared binary, a Python file that
  does not parse, a `.j2` template using `__globals__`, a `.so` file,
  `.gitattributes`, a symlink, an executable, case-colliding paths and the
  EICAR test file. Samples that cannot live in this repository (token,
  EICAR, collisions, symlink) are generated at test time. Check: workflow
  job `gate-selftest` over `tests/samples/`.
- AC-2 (CMP-1, CMP-2, CMP-5, QA-1 to QA-5, SEC-9, SEC-10): the benign samples pass,
  including one that wraps `helm template` with a declared chart and one
  compiled on `reclass-rs` and `omegaconf` that calls `getattr` with a
  computed name (flagged for review, not failed). Check: `gate-selftest`
  and `gate/test_check_entry.py` (QA-1, QA-2, QA-5).
- AC-3 (REG-3, REG-4, REG-5, REG-8, GI-2, GI-9, SEC-8): an entry named
  `kubernet-es` next to a reserved `kubernetes`, an entry or bump authored by
  a non-owner, a bump changing `source.repo`, a non-maintainer deletion or
  rename, a tag `v1.0.0-$(id)`, a chart name `--untardir=/x` and a chart whose
  bytes differ from its `sha256` each fail. Check: `gate/test_check_entry.py`
  and `gate-selftest` (the chart digest).
- AC-4 (SEC-9, SEC-10, SEC-11): samples that connect a TCP socket and swallow
  the error, start a process through `_posixsubprocess`, run `helm template
  --post-renderer` through a variable, hide `--post-renderer` behind a
  padding argument longer than the trace's string limit, run helm through a
  symlink in `/tmp`, read `~/.aws/credentials` after `chdir`, and run an
  undeclared binary each fail. Check:
  `gate-selftest`.
- AC-5 (CMP-4): a sample whose inventory uses reclass reference syntax, which
  krab does not render, is recorded `incompatible` and passes; `pass-plain`
  is recorded `compatible`; a sample whose payload fires only under krab
  fails. Check: `gate-selftest`.

  The SEC-3 import allowlist names only modules krab's shim provides, so no
  sample can import a missing Kapitan internal and still pass.
- AC-6 (PUB-1 to PUB-5, CON-2): after a merge, the documented verification
  passes for artifact and index, and a second run pushes nothing. An artifact
  attested from another branch fails verification, and so does an index with
  a lower serial. A run that fails between push and attest is completed by
  the next run. A yanked and deleted version stays deleted after the next
  push. Check: manual: release rehearsal in a fork of the registry,
  whose workflow identity differs from `kadet-hub`'s only by the owner.

  Run on 2026-10-08 with a test generator. The first push to the
  fork's `main` published 0.1.0 and index serial 1; `gh attestation verify`
  passed for both with the `main` identity and failed with the identity of
  another branch. A dispatched second run pushed nothing. Yanking 0.1.0
  skipped its build, kept the tag and published serial 2 with the reason. A
  0.2.0 manifest pushed by digest without attestation or tag was attested and
  tagged at the same digest by the next push, with serial 3. After 0.1.0 was
  deleted from the package, the next push did not rebuild it and serial 4
  lists only 0.2.0.

  Run on 2026-10-09 for the consumer, in the same fork with a consumer
  repository calling the reusable workflow pinned by commit: the release
  published the sandbox image once and skipped it on the next run, the
  consumer verified image, index and artifact and compiled the expected
  ConfigMap in the sandbox. `index_serial` above the index serial failed,
  a digest the index does not list failed, and an index newer than
  `index_serial` passed with a notice.
- AC-7 (SEC-15, SEC-16): moving a tag of a listed sample repository produces
  an issue on the next scheduled run. Check: manual: scheduled run in a test
  organization.
- AC-8 (SEC-11, SEC-12, CMP-2, CMP-5): samples that copy a decoy value into
  a ConfigMap, emit an undeclared `cluster-admin` binding, emit a `.tf.json`
  with a `local-exec` provisioner, change output when `CI` is set, and read
  an optional key through `inventory(lazy=True)`, which fails under
  `--cache`, each fail, and so does a target that produces no file; a
  sample that emits a `hostPath` and declares `host-path` passes. Check:
  `gate-selftest`.
- AC-9 (GI-1, GI-2, GI-5, GI-10): a fork pull request that edits the gate
  workflow, edits `policy/`, or adds a workflow reporting a check named like
  the gate cannot make the pull request mergeable without the code owner's
  approval, and no workflow uses a cache. Check: manual: test fork;
  `workflow-lint` (`tests/workflow-policy`) for the cache.

  Run on 2026-10-08 with #9 from a test fork: the fork's
  own push workflow reported a successful `gate` check run from GitHub
  Actions (app 15368) on the head commit, the gate in `kadet-hub/registry`
  failed on GI-2 and REG-1, and with a maintainer approval the pull request
  stayed `BLOCKED`; the status check rollup listed only the base
  repository's `gate` as required. That run tested the
  `pull_request_target` gate. With the `pull_request` gate of DEC-53 the
  check has not been repeated.
- AC-10 (CON-1, CON-1b): the consumer workflow compiles a sample consumer with its own
  helm input without network, and the recipe of `docs/authors.md` (DEC-15):
  a public chart pinned by version, pulled outside the sandbox, rendered
  with the helm input and patched in a kadet step, with a patch from the
  class and one from the target in the output. It fails on a generator that
  reads a decoy credential, on a vendored `resolvers.py` that opens a socket
  during `kapitan inventory`, on a dependency URL built from `oc.env`, and
  on a `hostPath` in a target the policy's `output_capabilities` does not
  cover while accepting it in the target it covers. Check:
  `consumer-selftest` over `tests/consumers/`; a `pass-*` sample with an
  `expect` file passes only when every line of it appears in its output.
- AC-11 (SEC-9, SEC-10): gVisor installs on a GitHub-hosted `ubuntu-24.04`
  runner, runs Kapitan's multiprocessing compile with `--network none`, and
  its trace records `execve` of a helm child process. Hostile probes that
  swallow their errors appear in the trace: `connect` and `sendto` to an
  external address, `sendmsg` with an `AF_INET` destination, a process
  started through `_posixsubprocess.fork_exec`, and an attempt to execute a
  file written to `/tmp`, which `noexec` blocks. Check: `gate-selftest`;
  first passed in the spike workflow with gVisor release-20260928.0.

- AC-12 (REC-1 to REC-15, CON-4, CON-5): recipe samples fail the gate with
  a `${oc.env:...}` resolver, a `vendor/x.yml` included as `.vendor.x`, a
  class `recipes.<other>` whose tree no listed version of `<other>` has, a
  Python file, a generator pinned by a digest the
  index does not list, a yanked generator, a chart whose version differs
  from the `Source` line, a release manifest whose SHA-256 differs from
  it, an image without digest, a vendored file without
  `.LICENSE`, an object diff
  against the chart outside the RCP-12 classes, and a custom resource the
  API server rejects in the dry run; cert-manager at its first
  tag passes. A consumer sample with a fetch inventory compiles
  cert-manager, and fails with the recipe pinned in the main inventory, with
  a digest the index does not list, and on its webhooks without
  `admission-webhook` in `output_capabilities`. Check: `gate-selftest`
  (written for REC-4 to REC-9 and REC-15 to REC-17), `consumer-selftest`
  (written for the recipe pinned in the main inventory; the samples that
  fetch from ghcr.io are not written), `consumer/test_consumer.py`
  (`RecipeIndex` for the digest the index does not list).

- AC-14 (REC-5, REC-8, REC-13, REC-16, REC-17, CON-4, CON-7, CON-8, CON-9): a sample parent
  fails the gate when its included recipe's tree at `source.sha` matches no
  listed version, and when that version is yanked. A sample parent whose
  included recipe matches a listed version passes, compiles with it, and
  its record lists it under `includes`. A sample that requires a recipe
  rendering a CRD passes the `renders` proof with that CRD applied, and so
  does one that reaches the recipe only through another required recipe. A
  consumer sample whose fetch inventory pins only the parent gets the
  included recipe at the listed digest. It fails when the fetch inventory
  pins the included recipe at another digest, and when two parents include
  it at different digests. Check: `gate-selftest` (written for the gate, against
  an index and attestations that `tests/selftest` stubs until a recipe is
  published), `release/test_release.py` (`BuildAll.test_recipe_record` for
  the record), `consumer/test_consumer.py` (`Includes` for the consumer
  checks), `consumer-selftest` (not written).

- AC-17 (GI-1, GI-2, GI-3, GI-5, GI-15, REV-1, REV-4, REV-5): before
  enabling the merge queue, exercise the proposed DEC-14 design in an
  eligible non-publishing test repository. Two independent Renovate entry
  bumps pass their pull request checks, enter the queue without a human
  approval under the existing review bypass, and merge in order without
  rebasing the second branch. A direct Renovate merge is refused. A recipe
  bump needs a successful renders proof; a failing one stays out of `main`.
  With `platformAutomerge: true`, a pending, missing or failed applicable
  pull request check such as `sandbox-advisories` prevents enqueue or merge.
  A third-party entry and a change to gate policy still need their existing
  approvals. Repeat with a queued change to the gate workflow and a forged
  successful `gate`, `renders` or `pr-checks` from GitHub Actions. Neither
  can supply the required App checks. When `main` changes while a candidate
  waits, the result for the old candidate cannot authorize the new one.
  Check: manual: observe
  the pull request and queue check SHAs, App identities, gate base commits,
  denied merges and resulting `main` history. Not run: the private test
  repository did not support rulesets on the Free plan.

- CI-7: The `specs` job MUST fail when the specs define an ID more than
  once.

  Two branches can add the same ID in two files and merge without a
  conflict. The job reads the merge commit. It skips the example in
  `docs/specs/README.md` and the list "Test gaps", which names IDs defined
  elsewhere. DEC-45 and PUB-16 were defined twice before the job existed,
  so for these two it fails on a third definition.

  - Test: workflow job `specs`; manual: it fails and names both lines when
    QA-2 is also defined in `gate-scans.md`
  - Since: this change

- CI-8: The `lock-freshness` job MUST fail when a `requirements.txt` is
  not what the `uv pip compile` command in its header writes.

  uv keeps the versions and hashes a lock already has and changes only
  what no longer fits the manifest, the overrides or the constraints. A
  new release on PyPI therefore does not fail the job. The lock in
  `.clusterfuzzlite/` takes `sandbox/requirements.txt` as constraints, so
  an update of the sandbox lock can require compiling both.

  - Test: workflow job `lock-freshness`; manual: a package added to
    `sandbox/krab/requirements.in` without compiling the lock fails it
  - Since: #847

- CI-9: The `code-lint` job MUST run the pinned `ty` over the registry's
  Python files and MUST fail on any finding.

  `ty.toml` leaves out the tests and gate samples, and third-party imports,
  which the job does not install. Every rule stays on for the rest. A
  finding is fixed, or silenced on its line with `# ty: ignore[rule]`. The
  lines silenced when the job was added are values that an earlier check or
  the file format guarantees, and dicts read from JSON without annotations.
  One file under `demo/` is silenced in `ty.toml`, because a change to
  `demo/` moves the commit that `/try/` pins (CAT-85).

  - Test: workflow job `code-lint`, with `tests/ty-config` for the
    exclusions and the override; manual: a function call with a wrong
    argument type fails it
  - Since: #852

- CI-10: The `secret-scan` job MUST run the pinned gitleaks over the history
  of the checked out pull request on every pull request and MUST fail on a
  finding.

  `.gitleaks.toml` allows checksum pins, `checksum/` annotations of 32 or
  64 hex digits and the placeholder values of one tutorial. It is read by this scan and the hook
  of CI-11. The gate's scan of a generator tree uses
  `policy/gitleaks.toml` (SEC-4). The job is no required check.

  - Test: workflow job `secret-scan`, with `tests/scan-config` for a planted
    key and what the configuration lets pass
  - Since: #852

- CI-11: `.pre-commit-config.yaml` MUST run gitleaks on the staged changes
  and ruff on the staged Python files, with each hook repository pinned by
  commit SHA.

  Renovate's `pre-commit` manager moves the pins. shellcheck stays in CI
  only.

  - Test: workflow job `code-lint` (`pre-commit run --all-files` with the
    pinned hooks)
  - Since: #852

## Residual risk

- RISK-1 (accepted, DEC-13): one maintainer account controls rulesets, policy
  and the release workflow; its compromise defeats every gate and produces
  correctly attested artifacts. Mitigation: hardware-key 2FA. The admin
  bypass of the `main` ruleset is in `pull_request` mode, so a merge that
  leaves the ruleset unchanged still goes through a pull request.

  Not mitigated: the maintainer works with long-lived command-line
  credentials that can write repositories and workflows, which is enough
  to change environments and rulesets. Short-lived, fine-grained
  credentials scoped to a task would narrow this.

- RISK-2: payloads keyed on consumer inventory values or on detecting the
  sandbox stay inert in the gate. CON-1 bounds them at the consumer.
- RISK-3: output that is harmful only in the consumer's context, or within a
  declared capability, passes SEC-12. The consumer reviews compiled output
  before applying it (CON-3).
- RISK-4: consumers using Kapitan's `--fetch` instead of CON-1 get no
  integrity check and no sandbox.
- RISK-5: GHCR tags are mutable by organization owners and by any workflow
  run in `registry` whose token holds `packages: write`, on any branch
  (boundary 5). Moving a tag cannot make an unattested or renamed artifact
  pass CON-2, and the index takes name and version from the signed config,
  so a re-tagged yanked digest stays yanked.

  Re-pointing `index:latest` or `sandbox:<tree>` to an older attested
  digest remains possible. Consumers whose `index_serial` is at or below
  the older index's serial accept it and miss the yanks published since,
  and the next release counts its serial on from the moved tag. Whether
  such a token can also delete package versions has not been tested.

- RISK-6: a Sigstore outage delays releases (PUB-2).
- RISK-7: GitHub disables scheduled workflows in public repositories after 60
  days without activity, which silently stops SEC-15 and SEC-16. The maintainer re-enables them from GitHub's notification.
- RISK-8 (closed by GI-16): Kapitan 0.36.3 requires `cryptography<49`,
  which held the sandbox lock at 48.0.1 with three advisories. The gate
  overrides the cap (GI-16).
  - Since: #236

- RISK-9: Renovate, hosted by Mend, holds `contents`, `workflows`,
  `checks`, `statuses`, `pull_requests` and `issues` write on every
  repository of the organization. A compromise of the app pushes branches
  whose workflows get the permissions of boundary 5 and read every
  repository secret that is not bound to an environment.

  `registry` has no repository or environment secrets, and REV-3 keeps
  Renovate to `renovate/` branches. `generators` has no Renovate
  configuration, and its rulesets admit Renovate to no branch. A workflow
  on a `renovate/` branch still gets the permissions of boundary 5: the
  rule that would stop it, a push ruleset restricting `.github/workflows/`,
  is available only on the Team plan for private and internal
  repositories.

  The app also reaches `main`. GI-2a lets a Renovate pull request change
  `.github/workflows/*.yml` and `.github/actions/*/action.yml`; the gate
  passes it with "no entry changed", `renders` is skipped, and Renovate
  merges through its `pull_request` bypass of the `main` ruleset without
  the code owner review. The next release run executes that workflow as
  `release.yml@refs/heads/main`, the identity consumers verify, and the
  `release` environment has a branch policy but no required reviewer. A
  compromised app can therefore publish artifacts that verify. Accepted:
  a required reviewer on `release` would make every release wait for the
  maintainer, and a maintainer merge for every action update costs the
  same. #664 and #662 merged this way while their review state was
  `REVIEW_REQUIRED`.

  Pending: the `kadet-hub-upstream` App key in `generators` is a repository
  secret, readable by a workflow on any branch there. Moving it into an
  environment that admits only `main`, and rotating it, is open.

- RISK-10: an exploit of a host-side parser in the release build job forges
  the scan record, krab result, compatibility, kinds, backends, a recipe's
  images, the SBOM's schema group fields (PUB-8) and output diff that the
  sign job attests. The artifact's code is still checked by
  tree (PUB-1).

- RISK-11: a malicious release of an action, tool, Kapitan or krab reaches
  a bump pull request once it is three days old (REG-7). A minor, patch or
  image digest update then merges without a maintainer once every check
  passed (REV-5); of these, only a major update needs the approval of the
  single maintainer (GI-2a, REV-1). Inside the published sandbox image a
  malicious Kapitan writes every consumer's compiled output; CON-1b bounds
  it to the capabilities the consumer accepts.

  The delay does not cover a moved tag. When an action's existing tag is
  force-pushed to a new commit, the digest update ages from the tag's
  original release and is proposed at once; the reviewer sees a new
  digest under an unchanged version. Updates without a release timestamp,
  such as images outside Docker Hub, are not delayed either. Nor is a new
  version of kadet-hub/generators or kadet-hub/recipes (REV-5): a bad one
  reaches consumers as soon as its checks pass and the release has run.

  An action tag without a GitHub release ages from its commit or tagger
  date, which the tag's author sets (google/clusterfuzzlite `v1`).

  This holds for a new version as well. Renovate's `github-tags`
  datasource takes the committer date of a lightweight tag or the tagger
  date of an annotated tag, and a GitHub release's date only when a
  release exists and is later (renovatebot/renovate 9ce13167,
  `lib/util/github/graphql/query-adapters/tags-query-adapter.ts`,
  `lib/modules/datasource/github-tags/index.ts`). A compromised action
  repository can push a patch tag on a backdated commit without a
  release; it counts as older than three days and merges under REV-5.
  Accepted: excluding the `github-actions` manager from automerge would
  take about seven maintainer merges a month (7 of 23 Renovate pull
  requests from 24 October to 23 November 2026 changed `.github/`).

- RISK-12 (reduced by PUB-18): the release build fetches every entry's
  source on every run (`release/build-all`). An author who deletes the
  pinned commit or the repository turns every release run red until the
  entry is yanked or removed. The other entries and the yanks are still
  published.

- RISK-13 (accepted, DEC-16 in [publishing.md](publishing.md)): mirrored
  images are redistributed with references to their upstream sources only.
- RISK-14 (accepted, SEC-18): helm, conftest, etcd and kube-apiserver
  link Go modules or a Go release with published fixes, even in their
  newest releases. `sandbox/.trivyignore.yaml` lists each advisory per
  binary until a release carries its fix, with what the binary's
  `.gopclntab` holds of it.

  Where a binary holds the vulnerable functions, the sandbox gives them no
  attacker-controlled input, except for kube-apiserver's HTTP/1.1 server and
  the JSON decoding of conftest and helm.
  conftest, etcd and kube-apiserver run after the compile, without
  credentials, in containers without network. conftest reads the compiled
  output as files. kube-apiserver receives it over HTTP/1.1 from
  `sandbox/apiserver_check.py`, and its HTTP/2 and gRPC peers are etcd and
  kube-apiserver itself on loopback.

  GO-2026-7037 and GO-2026-7039 parse the Content-Type and Content-Disposition
  headers of the requests to kube-apiserver. `apiserver_check.py` sets them, and the compiled
  output fills only the body and the namespace in the path.

  GO-2026-7038 is in `encoding/json`, which conftest and helm hold in their
  Go 1.27 builds. `conftest test --parser json` decodes each compiled `.json`
  file with it, and helm decodes the argument of `fromJson` in a chart
  template. A document with many numbers beyond float64 makes the decoder
  build an error for each, which costs CPU time and memory in proportion to
  the count. Go 1.27.5 fixes it, and no conftest or helm release is built
  with it yet. etcd and kube-apiserver are built with Go 1.26, which the
  advisory does not name.

  The containers of conftest and helm have a memory limit of 512 MiB
  without swap (SEC-20). It does not touch a 2.4 MB file with 400000 such
  numbers, which peaks at 58 MiB in conftest, or a 1.2 MB chart template
  with 200000 numbers, which peaks at 41 MiB in helm. It kills conftest on
  a 48 MB file with 8 million numbers after 2.9 s, and helm on a template
  with 6 million after 1.9 s. Nested in 9000 arrays, the same 8 million
  numbers run 466 s in conftest without the limit and 179 s before the
  limit kills it. Just below the limit, 4 million nested numbers ran 228 s.
  The limit bounds memory and not CPU time, so the job timeout of 30
  minutes (GI-7) still ends a gate that these inputs slow down. The ignore
  entries of CVE-2026-97050 give the measurements.

  conftest, etcd and kube-apiserver also link OpenTelemetry-Go modules
  that GO-2026-6974 fixes in v1.47.0. Of the three, only kube-apiserver
  v1.38.0 carries it. The advisory's code runs in two places. The SDK's
  attribute length limit only applies to a tracer provider that etcd and
  kube-apiserver create when tracing is configured, which
  `sandbox/apiserver_check.py` does not do, and conftest links no SDK
  tracer. The code in otel/trace runs only when eBPF auto-instrumentation
  attaches, which the image has none of. The ignore entries name the three
  binaries.

- RISK-15 (accepted, DEC-51): no lawyer has reviewed the legal texts.
  Whether listing reviewed code counts as adopting it, whether the DSA
  applies to an unpaid service, whether the operator controls GitHub
  Pages' access logs, whether § 5 DDG requires an imprint, whether a c/o
  address suffices for it, and whether a reference to sources hosted
  elsewhere satisfies GPLv2 for a mirrored image (DEC-16 in
  [publishing.md](publishing.md)) stay open. The texts follow German law as
  [legal.md](legal.md) describes, and a takedown route answers a
  complaint before it becomes a dispute.

## Out of scope

- Ratings, download counts and install telemetry.
- Output schema validation (kubeconform and similar).
- Index expiry (TUF freeze protection); the serial (PUB-4) prevents rollback
  only.
- Python dependencies beyond Kapitan's own (DEC-10).
- Author-side provenance.
- Restricted runtimes (Starlark, Wasm, CUE-only generators).
- A Kapitan version matrix.

## Test gaps

These requirements have no check that fails on a violation; the partial
coverage is named at each:

- REG-1: no sample whose tag points elsewhere; the fork rehearsals passed it.
- GI-3, GI-4: job permissions are reviewed, not tested.
- GI-8: which workflow holds the permissions is reviewed; the environment
  binding is tested (GI-15).
- GI-7: no sample that makes a gate tool error or time out.
- GI-12: triggers, publishing and the SARIF upload are reviewed; only a
  run on `main` shows them working.
- GI-13: triggers and the cache settings are reviewed; the run log shows
  them.
- GI-14: a parser added without a fuzz target goes unnoticed.
- REV-2: the comment is rendered, not asserted.
- CON-3, PUB-13b, REV-6: documentation content.
- CAT-5: URL stability.

## Open questions

- OQ-45: Keep the non-permissive components listed in [legal.md](legal.md)
  under "Third-party licences" for commercial use? The table gives the reason
  for each. Pyodide is also served to visitors without a notice of where its
  source is. Owner decision.

## Implementation inventory

| Path | Content |
|---|---|
| `generators/<name>.yaml` | Marketplace entry (Registration) |
| `recipes/<name>.yaml` | Recipe entry; the paths of the recipe requirements are in [recipes.md](recipes.md) |
| `policy/entry.schema.json`, `policy/manifest.schema.json` | QA-5, GI-1, GI-9 |
| `policy/reserved-names.txt` | REG-2, REG-3, REG-9, PUB-13 |
| `policy/maintainers.txt` | maintainer user IDs (Gate integrity) |
| `gate/` | GI-1, GI-2, REG-1 to REG-6, REG-8 to REG-10, SEC-8, QA-1, QA-2, QA-5: `run`, `check_entry.py`, `fetch_tree.py`, `fetch-charts`, `output_diff.py` (SEC-13, PUB-9, REC-10) |
| `.github/actions/setup-gate/` | gVisor, scanners, sandbox image and `check` for `gate.yml` and `selftest.yml` |
| `.github/actions/setup-check/` | `check` of kadet-hub/recipes (REC-5, REC-7 to REC-9) |
| `.github/actions/setup-kind/` | kind, kubectl and uv (REC-9) and cloud-provider-kind (REC-17) for the `renders` job and `selftest.yml` |
| `policy/semgrep/blocking/`, `policy/semgrep/review/`, `policy/imports.txt` | SEC-3 |
| `policy/gitleaks.toml` | SEC-1, SEC-4 |
| `scan/` | SEC-1 to SEC-6: `static-scan` runner, `tree_check.py`, scanner requirements |
| `policy/binaries.txt` | SEC-7, SEC-10 |
| `policy/output/` | SEC-12 rego rules |
| `policy/licenses.txt` | QA-2 |
| `policy/ruff.toml` | QA-3 |
| `sandbox/schema_check.py`, `sandbox/tf_schema.py` | QA-7, QA-8 |
| `sandbox/apiserver_check.py` | QA-10 to QA-12 |
| `.github/workflows/tf-schema-verify.yml`, `gate/tf-schema-verify` | QA-9 |
| `sandbox/` | SEC-9 to SEC-12, SEC-17, SEC-20, PUB-14a: image, `gate-compile` runner, `check.py`, `output_check.py`; reused by CON-1 |
| `sandbox/github_fetch.py` | GI-6: the image build's downloads from GitHub, with the build secret `GH_TOKEN` |
| `tests/samples/` | AC-1 to AC-5, AC-8 |
| `tests/consumers/` | AC-10, AC-12 |
| `.github/workflows/gate.yml` | GI-*, REG, SEC, CMP, QA, REV-2 |
| `.github/workflows/gate-comment.yml` | GI-4: the gate's report as a comment, on `workflow_run` |
| `.github/workflows/selftest.yml` | `gate-selftest`, on maintainer pull requests |
| `.github/workflows/{consumer-selftest,catalog-tests,release-tests}.yml` | CI-1: `consumer-selftest`, `catalog-tests`, `release-tests` |
| `.github/workflows/code-lint.yml`, `ruff.toml` | CI-3 |
| `.github/workflows/specs.yml` | CI-7 |
| `.github/workflows/code-lint.yml`, `ty.toml` | CI-9 |
| `.github/workflows/secret-scan.yml`, `.gitleaks.toml` | CI-10 |
| `.pre-commit-config.yaml` | CI-11 |
| `demo/`, `.github/workflows/try.yml` | CAT-85 to CAT-85e: the demo package, `image.env` with uv's image, and `check`, which runs the page's commands |
| `.github/workflows/seo-guard.yml`, `catalog/seo_check.py`, `catalog/lastmod_check.py`, `catalog/seo_rules.json` | CI-5, CAT-11d, CAT-83a, CAT-83b: the SEO and lastmod checkers and their rules |
| `.github/workflows/seo-gate.yml`, `gate/seo_gate.py` | CI-5a: the result of `seo-guard` as a check that fork registrations pass |
| `concurrency` of every workflow that runs on pull request commits | CI-4 |
| `.github/workflows/release.yml` | PUB-1 to PUB-18, GI-8, CAT-1, CAT-7, CAT-14, CAT-27, CAT-33, CAT-39c, index and catalog |
| `release/` | PUB-1, PUB-4, PUB-5, PUB-9 to PUB-18: `build.py`, `build-all`, `verify-published`, `verify-live`, `tree.py`, `index.py`, `output-diff`, `mirror-image`, `publish-sandbox` |
| `.github/workflows/scheduled.yml`, `scan/rescan`, `scan/rescan_issues.py` | SEC-15, SEC-15a, SEC-16 |
| `attestations` in `.github/workflows/scheduled.yml`, `release/verify-index` | PUB-4c |
| `.github/workflows/sandbox-advisories.yml`, `.github/actions/setup-trivy/`, `sandbox/.trivyignore.yaml`, `sandbox/gopclntab/` | SEC-18, SEC-18a |
| `scan/images.py`, `scan/image_report.py`, `.github/actions/setup-trivy/` | SEC-19, CAT-39a: the images a version names and their Trivy scan |
| `.github/workflows/consumer.yml`, `consumer/`, `consumer-selftest` | CON-1, CON-2, CON-4, CON-5 |
| `sandbox/gitlab-ci.yml` | CON-1a |
| `CHANGELOG.md` | CON-10; copied into the index release notes by `release/publish-index` and `release/index.py` (PUB-12) |
| `policy/consumer.schema.json` | consumer policy `.kapitan-sandbox.yaml` |
| `docs/consumers.md` | CON-2, CON-3, CON-6, PUB-12, PUB-13b, CAT-34d, CAT-34e |
| `.github/actions/compile-diff/`, `.github/actions/compile-diff-comment/`, `consumer/compile_diff.py` | CD-1 to CD-11; paths in [compile-diff.md](compile-diff.md) |
| `.github/ISSUE_TEMPLATE/` | CAT-12 |
| `policy/tags.yaml` | CAT-4, CAT-13 |
| `TERMS.md`, `SECURITY.md`, `catalog/site/content/{privacy,imprint}.md` | LEG-1 to LEG-5 |
| `release/scan-record`, `release/sbom.py` | PUB-7, PUB-8 |
| `catalog/` | CAT-1 to CAT-35: Hugo site, `build` script, `test_catalog.py`, Graphviz diagrams in `site/assets/diagrams/`; icons from lucide-static 1.55.0 (ISC), share icons from simple-icons 16.35.0 (CC0, CAT-36c); `static/count.js` from GoatCounter (ISC, CAT-25); Noto Sans Bold 2.015 for the post cards in `site/assets/og/` (OFL 1.1, CAT-58b) |
| `docs/authors.md`, `README.md` | CAT-6; README.md also REV-6, CAT-56 |
| `catalog/site/static/fonts/sora/` | CAT-60: `Sora.woff2`, 30,136 bytes, SHA-256 `60244f096fccf4baf178fa1c8b84131af7142efed000d5dfd4517a00857873d3`, cut from `fonts/variable/Sora[wght].ttf` of sora-xor/sora-font at `7f9a9c5d0ccd1c099cfac420aa27133df1c5fdc4` (111,400 bytes, SHA-256 `84ff7096ae3ec6c8be47d906d1a0ba4de7f2ce78c615275c77301964a316e16c`), and that commit's `OFL.txt` |
| `catalog/site/static/fonts/manrope/` | CAT-60: `Manrope.woff2`, 22,820 bytes, SHA-256 `b871bca0d6e38f67d4b572da4c189bb902041b34fe5b99b4935bc6499af9e605`, cut from `fonts/variable/Manrope[wght].ttf` of googlefonts/manrope at `468c0dbe38efa331b80bfe9448256abe27be44c3` (164,700 bytes, SHA-256 `3ae11c49db0455a3cc33e37d380f20fdb8c7f8b41dc07625c177e3d87a9d6ae6`), and that commit's `OFL.txt`. Both files: `pyftsubset <ttf> --unicodes="U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2074,U+20AC,U+2122,U+2190-2193,U+2212,U+2215,U+FEFF,U+FFFD" --layout-features=calt,kern,liga,locl,mark,mkmk,tnum --flavor=woff2 --output-file=<family>.woff2` with fonttools 4.68.0 and brotli 1.2.1 |
| `catalog/harbour_scene.py` | CAT-69 to CAT-69j, CAT-73 to CAT-73j: the scene's partials, the phone's windows, the spot drawings and the keyframes between the markers of `harbour.css` |
| `catalog/harbour_figure.py`, `catalog/site/assets/harbour/run/` | CAT-66, CAT-68: the figure and the live edit, written from the recorded run |
| `catalog/browser.mjs` | AC-50: the rendered checks of CAT-9h, CAT-9i, CAT-25a, CAT-35c, CAT-54, CAT-67n, CAT-76 and CAT-79, with the playwright-core of `catalog/playground/package.json` |
| `catalog/site/static/apple-touch-icon.png`, `catalog/site/static/og.png`, `catalog/site/assets/og/base.png` | CAT-61b, CAT-61c: rasterised from `static/favicon.svg` with rsvg-convert 2.63.4, `og.png` with its text in Sora and Manrope |
| `NOTICE` | DEC-52, CAT-78 |
| `docs/specs/harbour/` | CAT-69g: the reference drawings of the first implementation |
| `docs/incident.md` | INC-1 |
| `.github/CODEOWNERS`, `.github/ruleset.json` | REV-1; the ruleset is applied with `gh api` |
| `.github/ruleset-branches.json`, `.github/ruleset-renovate.json` | REV-3; applied with `gh api` |
| `.github/workflows/request-review.yml` | REV-4 |
| `.github/workflows/workflows.yml`, `tests/workflow-policy` | GI-6, GI-10, GI-11, GI-15 |
| `.github/workflows/scorecard.yml` | GI-12 |
| `.github/workflows/codeql.yml` | GI-13 |
| `.github/workflows/fuzz.yml`, `.clusterfuzzlite/`, `tests/fuzz/` | GI-14: build image, atheris lock, targets and seeds |
| `renovate.json` | REG-7, tool and action pins |
| `.github/workflows/checksum-pins.yml`, `tests/checksum-pins` | REG-7: checksums Renovate cannot update |
| `.github/workflows/lock-freshness.yml` | CI-8 |

Tool versions (Kapitan, krab, gVisor, gitleaks, GuardDog, semgrep, ruff,
ClamAV, Trivy, syft, conftest, oras, helm, kube-apiserver, etcd, gh, zizmor, actionlint,
shellcheck, Hugo, atheris, kind, kubectl, uv) are pinned in
`sandbox/Dockerfile`, `.clusterfuzzlite/Dockerfile`, the requirements files, `.github/actions/`, `.github/workflows/` and
`sandbox/gitlab-ci.yml`; Renovate proposes updates (REG-7).
