# Kapitan generator marketplace: Registration

Status: Approved
Code: `generators/`, `policy/entry.schema.json`, `policy/reserved-names.txt`, `gate/check_entry.py`, `gate/run`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

## Registration

The source repository carries a manifest `kapitan-generator.yaml` in the
generator directory. The marketplace carries `generators/<name>.yaml`: where
the source lives, which commit is approved and who owns the entry. Owners are
GitHub numeric user IDs, because logins can be renamed and reclaimed.

```yaml
# generators/<name>.yaml (marketplace)
source:
  repo: https://github.com/<owner>/<repo>.git   # public github.com or gitlab.com
  path: <generator dir>          # "." for a single-generator repo
  tag: <tag>                     # semver suffix, e.g. v1.4.0 or argocd-v1.4.0
  sha: <40-character commit SHA>
owners: [<GitHub user ID>, ...]
exceptions: []                   # SEC-14
yanked: {}                       # <version>: <reason>; only a maintainer lifts one (INC-1a)
advisories: {}                   # <version>: [GHSA-…], maintainer only (INC-1)
```

```yaml
# <path>/kapitan-generator.yaml (source repository)
name: <name>
description: <one sentence>
tags: []                         # optional, from the list in the schema (CAT-4)
license: <SPDX identifier>
owners: [<GitHub user ID>, ...]
kapitan: ">=0.36.3,<0.37"
dependencies: []                 # must stay empty in version 1 (DEC-10)
binaries: []                     # e.g. "helm template" (DEC-9)
output_capabilities: []          # SEC-12
unparsed_outputs: []             # output globs SEC-12 cannot parse, e.g. "*.md"
charts: []                       # repo, name, version, sha256 of the .tgz, output_path
inventory_backends: [reclass-rs] # each one is compiled
fixtures: tests/consumer         # relative to the generator dir
schemas: schemas                 # optional, relative to the generator dir (QA-7)
```

The fixture project is an ordinary Kapitan project inside the generator
directory, so every check that scans the tree scans it too. Its compile
entries load the generator from `lib/<name>`, where the gate places the
fetched tree; this is the layout consumers use.

Recipe entries `recipes/<name>.yaml` have the same shape; REC-1 to REC-3 in
[recipes.md](recipes.md) say which of the rules below apply to them.

- REG-1: An entry MUST pin `source.sha` to a full commit SHA, and the gate MUST
  fail when `source.tag` does not resolve to that SHA.

  The tag is matched by its exact ref name. `git ls-remote` matches its
  patterns against the end of each ref name, so `refs/tags/v1.2.3` also
  returns `refs/tags/x/refs/tags/v1.2.3`, a tag the source repository can
  point at any commit. `gate/run` and the rescan (SEC-16) take the peeled
  `refs/tags/<tag>^{}` line, or the `refs/tags/<tag>` line of a
  lightweight tag, and ignore every other line.

  - Test: none (partial: `gate/run` checks it; no sample yet; the same resolution in `scan/test_rescan.py::Rescan.test_tag_matched_by_exact_ref_name`)
  - Since: #8; exact ref name: this change

- REG-2: `name` MUST match `^[a-z][a-z0-9-]{1,38}$`, MUST equal the entry's
  file name and MUST NOT be on `policy/reserved-names.txt`.
  - Test: `gate/test_check_entry.py` (`test_reserved_and_similar_names`, `test_bad_path_fails`)
  - Since: #8

- REG-2a: `policy/reserved-names.txt` MUST hold every package name the
  release workflow publishes under besides the entries: `index`, `sandbox`,
  `mirror` and `recipes`.

  A generator called `index` or `sandbox` would otherwise push its version
  tags into the package of the signed index or of the sandbox image, and
  the index job would list that package as a generator.

  - Test: `gate/test_check_entry.py::Entry.test_registry_packages_are_reserved`
  - Since: #410

- REG-3: The gate MUST fail a new entry whose name equals an existing or
  reserved name after removing `-` and `_`, and MUST flag it for the reviewer
  when it is within edit distance 1 of one.
  - Test: `gate/test_check_entry.py::Entry.test_reserved_and_similar_names`
  - Since: #8

- REG-4: A pull request adding an entry MUST be authored by one of the
  manifest's `owners` at `source.sha`, and the entry's `owners` MUST equal
  them.

  A mirror of someone else's repository with an edited manifest is caught by
  review, not by this check.

  - Test: `gate/test_check_entry.py::Manifest.test_failures`
  - Since: #8

- REG-5: A pull request changing an existing entry MUST be authored by one of
  its owners, by a maintainer, or by Renovate identified by the user ID of
  `renovate[bot]` with the head branch in the marketplace repository.
  - Test: `gate/test_check_entry.py` (`test_bump_by_stranger_and_repo_change`, `test_renovate_bump_needs_same_repo_branch`)
  - Since: #8

- REG-6: A version bump MUST increase the semver parsed from `source.tag`.

  A change that keeps `tag` and `sha`, such as a yank, is not a bump; a new
  `sha` under the same tag is.

  - Test: `gate/test_check_entry.py::Entry.test_bump`
  - Since: #8

- REG-7: Renovate MUST open a pull request updating `tag` and `sha` when the
  source repository publishes a newer matching tag.

  A regex manager in `renovate.json` reads `repo`, `path`, `tag` and `sha`
  in this order, so the entry schema fixes the order. Tags are compared
  within their prefix: `argocd-v1.4.0` only moves to a newer `argocd-v*`.
  `omegaconf` stays at `2.4.0.dev4`:
  Kapitan 0.36.3's omegaconf backend needs `ListMergeMode`, which later
  pre-releases removed. Runners stay on `ubuntu-24.04`: the scanner
  locks are for its Python, and actionlint 1.7.12 does not know newer
  labels.

  Each entry bump gets its own branch and pull request, named after the
  entry file: `renovate/generators/argocd.yaml`, titled `chore(deps): update
  generator argocd to argocd-v1.0.4`. A recipe entry says `recipe` instead of
  `generator`. A bump that Renovate merges itself (REV-5) comes at any time,
  the others in the weekly window. The default branch name would be shared by every entry of one
  source repository and major version.

  Renovate's `pre-commit` manager is switched on for the hook pins of
  CI-11.

  Renovate also bumps the tool pins and, where the source allows it, the
  checksum in the same pull request. Each pin uses one of three
  mechanisms:

  - Release asset: oras, gh, actionlint, zizmor, Hugo, gitleaks, conftest,
    krab, etcd, kind and uv are GitHub release assets. Their comment names
    `datasource=github-release-attachments`, which hashes the matching
    asset of the new release. The pinned value MUST be the exact release
    tag, because the datasource looks the release up by it; URLs that need
    the bare number strip the `v` with `${X#v}`, which BuildKit also
    expands in `ADD`. The sha256 MUST be that of the downloaded file, not
    of a file inside it, or Renovate keeps the old hash without an error.
    aquasecurity's IP allow list refuses requests that carry a token (GI-6),
    so two `hostRules` read trivy's releases and assets anonymously. Their
    `matchHost` stays below the repository path: Renovate lists the versions
    through GitHub's GraphQL API, which needs the token.
  - Image: kube-apiserver comes from the Kubernetes project's image on
    registry.k8s.io, Terraform from `hashicorp/terraform` on Docker Hub
    (verified publisher HashiCorp), both pinned as `tag@sha256:digest`.
    `sandbox/Dockerfile` copies kube-apiserver with `COPY --from`, which
    Renovate's dockerfile manager updates; `tf-schema-verify` copies
    terraform out with `docker create` and `docker cp`. Both binaries are
    identical to the dl.k8s.io and releases.hashicorp.com downloads. The
    Go toolchain of `sandbox/gopclntab/check` (SEC-18) is the Docker
    Official Image `golang`, pinned the same way.
  - Check: helm (`sandbox/Dockerfile`, `sandbox/gitlab-ci.yml`), gVisor
    and kubectl (`.github/actions/setup-kind/`) have neither a release
    asset nor an image published by the project. Renovate bumps the
    version only. On pull requests from `renovate/` branches the
    `checksum-pins` workflow runs `tests/checksum-pins` with
    `contents: read` and no secrets; it compares each checksum with the
    publisher's checksum file (helm `.sha256sum`, gVisor `.sha512`,
    kubectl `.sha256`, which holds the checksum alone) and fails with the
    line to paste.

  The release-asset comments have their own match string: `github-releases`
  also returns digests, a commit SHA, which it would write into a
  `_SHA256` field.

  The Python locks, `requirements.txt` under `scan/`, `sandbox/`,
  `sandbox/krab/` and `.clusterfuzzlite/`, go through Renovate's
  `pip-compile` manager. It reruns the `uv pip compile` command from the
  lock's header with `--upgrade-package`. Every option in that header
  MUST carry its value as `--option=value`. The manager skips a lock whose
  header has `--override <file>` or `-c <file>` and reports "pip-compile
  error" on the Dependency Dashboard, and the pins of that lock then get no
  update pull request. uv copies the command line into the header as
  typed.

  Two more regex managers keep the demo of CAT-85 current: one reads Kapitan's
  image from `demo/image.env`, the other the uptime-kuma recipe pin from
  `demo/src/kadet_try/__init__.py`.

  Renovate opens pull requests on Mondays before 06:00 Europe/Berlin
  (`schedule`, cron syntax), so they wait as one batch at the start of the
  week. Vulnerability fixes and the Dependency Dashboard's manual
  checkboxes are not bound to the schedule.

  Renovate proposes a version only once it has been published for three
  days (`minimumReleaseAge`), and `internalChecksFilter: strict` holds back
  the branch and the pull request until then. The age counts from the
  datasource's release timestamp: the publish time on PyPI and of GitHub
  releases and their assets, also for actions whose tag has a GitHub
  release; the last push of the tag on Docker Hub; the date GitHub
  announced a runner label. A version without a timestamp is held
  (`minimumReleaseAgeBehaviour: timestamp-required`), so a failed Docker
  Hub lookup delays the update instead of letting it through.

  A version bump from kadet-hub/generators or kadet-hub/recipes does not
  wait (`minimumReleaseAge: null`), because it was reviewed there (REV-5).
  Images outside Docker Hub never carry a timestamp, since their registries
  list tags without dates, and go through at once (`timestamp-optional`).
  A bump of a third party's entry on GitHub waits, because Renovate's
  `git-tags` datasource reads the dates of GitHub tags from GitHub's API. When
  Renovate can read a tag only through git, the tag has no date and the bump
  goes through at once. Security updates are not delayed (RISK-11).

  - Test: manual: `renovate --platform=local --dry-run=lookup` with sample
    entries (partial: no CI check). On 2026-10-16 the lookup with
    Renovate 44.161.2 held codeql-action 4.39.0, ruff 0.17.1 and semgrep
    1.181.0, each released less than three days before, and proposed the
    argocd and cilium entry bumps. On 2026-10-20 Renovate 44.171.1 held
    oras 1.3.5 and the clamav digest, proposed the external-secrets entry
    bump and kube-apiserver v1.37.1 from one release back, and held docker
    29.9.1 when the anonymous Docker Hub tag list failed, which
    `timestamp-optional` proposed. Checksums: lookup with tool pins set
    one release back; `checksum-pins` workflow. Python locks:
    `renovate --platform=local --dry-run=extract`. On 2026-11-07
    Renovate 44.188.2 skipped the `scan/`, `sandbox/` and
    `.clusterfuzzlite/` locks with "pip-compile error" and extracted all
    four once their headers used `--option=value`. The lookup then
    proposed ruff 0.17.3 and semgrep 1.183.0 for the scan. Trivy: on
    2026-12-23 the digest lookup of Renovate 45.49.5 ran against GitHub with
    an invalid platform token. It failed on the token without the two
    `hostRules`, and with them returned the published sha256 of v0.77.0.
  - Since: #6; release age: #259; checksums: #292; timestamps required:
    #306; recipe entries: #378; branch and title per entry: #381; kind,
    kubectl and uv: #389; golang: #581; lock headers: #633; trivy
    without a token: #845

- REG-8: `source.repo` and `source.path` MUST NOT change after registration
  unless the pull request is authored by a maintainer.
  - Test: `gate/test_check_entry.py::Entry.test_bump_by_stranger_and_repo_change`
  - Since: #8

- REG-9: A removed entry's name MUST be added to `policy/reserved-names.txt`.
  - Test: `gate/test_check_entry.py::Entry.test_removal_reserves_name`
  - Since: #8

- REG-10: The source repository of a generator entry MUST have a
  `SECURITY.md`. On github.com it MUST also have private vulnerability
  reporting enabled. On gitlab.com its `SECURITY.md` MUST name a private
  contact. The gate MUST fail a new entry or a bump whose source
  repository does not meet this.

  Reporters of a vulnerability in a listed generator are sent to its
  repository ([SECURITY.md](../../SECURITY.md)), so that repository has to
  say how to report and offer a private channel.

  The gate looks for `SECURITY.md` where GitHub does: at the root, in
  `.github/` and in `docs/` of `source.sha`, and then in the owner's
  public `.github` repository, which GitHub uses as the default for every
  repository of that owner without a file of its own
  ([Creating a default community health file](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file)).
  kadet-hub/generators relies on that default in kadet-hub/.github
  (LEG-6).

  Private reporting is read from
  `GET /repos/{owner}/{repo}/private-vulnerability-reporting`. GitHub
  lists that endpoint under the Metadata read permission and answers it
  without authentication for a public repository. The gate job's token
  holds Metadata read: its log lists it next to the permissions
  `gate.yml` sets, so the gate needs no further permission (GI-3). A
  failed request counts as not enabled (GI-7).

  The check runs whenever the entry approves a new commit: for a new entry
  and for a bump that changes `source.sha`. A repository that drops either
  after registration is refused at its next version, and entries
  registered before this requirement are checked at their next bump. A
  change that keeps `source.sha`, such as a yank, an advisory or an owner
  change, is not checked, so the source repository cannot hold up a yank
  (INC-1). Checking new entries only was considered; it would never check
  the entries registered before this requirement, nor a repository that
  removes its policy later.

  A gitlab.com source (GI-9) needs `SECURITY.md` in the same three places
  of its commit; the gate looks up no owner default there. Its private
  contact is a mail address or GitLab's confidential issues. The gate reads the first
  64 KiB of the first file in GitHub's order (`.github/`, root, `docs/`)
  and accepts it when it contains a mail address (text of the form
  `local@domain.tld`) or the word "confidential" in any case, as in
  confidential issues or GitLab's `/confidential` quick action. Whether
  the contact works is the reviewer's call. Requiring the words
  "confidential issue" was considered; the `SECURITY.md` of
  gitlab-org/cli asks reporters to create issues as `confidential` and
  would fail it. This answers OQ-16.

  Recipe entries are not checked; REC-1 lists the rules that apply to
  them.

  - Test: `gate/test_check_entry.py::Security` (`test_needs_security_md_and_private_reporting`, `test_gitlab_needs_a_private_contact`, `test_only_a_new_commit_is_checked`)
    (partial: the lookups in `gate/run` have no test); manual: on
    2026-10-29 the lookups with a personal token passed kadet-hub/registry
    and, after kadet-hub/.github#7, kadet-hub/generators at the argocd and
    talos pins through the organisation default; they found fluxcd's
    default with private reporting off for fluxcd/flux2-multi-tenancy, and
    neither for octocat/Hello-World. On gitlab.com they passed
    gitlab-org/cli and found no `SECURITY.md` in gitlab-org/release-cli
  - Since: #414
